"""Local web interface for Tentacles.

Flask maps URLs to Python functions.  Each function returns HTML rendered from
a Jinja2 template in ``tentacles/templates``.  The Flask app is created by a
**factory** (``create_app``) so tests can build an app pointing at a temporary
database without starting a real server.
"""

from __future__ import annotations

import os
from datetime import datetime

from flask import Flask, flash, redirect, render_template, request, url_for

from tentacles.errors import TentaclesError
from tentacles.sanitize import sanitize_html
from tentacles.service import Tentacles, open_app
from tentacles.sources import registry


def _format_when(iso: str | None) -> str:
    if not iso:
        return ""
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return iso[:16]
    return f"{dt.strftime('%b')} {dt.day}, {dt.year}"


def create_app(core: Tentacles | None = None) -> Flask:
    core = core or open_app()
    app = Flask(__name__)
    app.secret_key = os.environ.get("TENTACLES_SECRET", "tentacles-local-dev")
    app.jinja_env.filters["when"] = _format_when
    app.jinja_env.filters["safe_html"] = sanitize_html

    @app.context_processor
    def inject_counts():
        return {"counts": core.counts(), "source_names": registry.names()}

    @app.errorhandler(TentaclesError)
    def handle_error(exc: TentaclesError):
        flash(str(exc), "error")
        return redirect(request.referrer or url_for("inbox"))

    @app.get("/")
    def inbox():
        items = core.list_items(unread=True, limit=100)
        return render_template("inbox.html", items=items, heading="Unread")

    @app.get("/starred")
    def starred():
        items = core.list_items(starred=True, limit=100)
        return render_template("inbox.html", items=items, heading="Starred")

    @app.get("/all")
    def all_items():
        items = core.list_items(limit=100)
        return render_template("inbox.html", items=items, heading="All items")

    @app.get("/subscriptions")
    def subscriptions():
        return render_template("subscriptions.html", subscriptions=core.list_subscriptions())

    @app.get("/subscriptions/<int:subscription_id>")
    def subscription_detail(subscription_id: int):
        sub = core.get_subscription(subscription_id)
        items = core.list_items(subscription_id=subscription_id, limit=100)
        return render_template("subscription.html", subscription=sub, items=items)

    @app.post("/subscriptions")
    def add_subscription():
        url = (request.form.get("url") or "").strip()
        source_type = request.form.get("source_type") or "auto"
        sub, count = core.subscribe(url, source_type=source_type)
        flash(f"Subscribed to {sub.title} ({count} items).", "ok")
        return redirect(url_for("subscription_detail", subscription_id=sub.id))

    @app.post("/subscriptions/<int:subscription_id>/refresh")
    def refresh_one(subscription_id: int):
        results = core.refresh(subscription_id)
        _, count = results[0]
        flash(f"{count} new item(s).", "ok")
        return redirect(url_for("subscription_detail", subscription_id=subscription_id))

    @app.post("/subscriptions/<int:subscription_id>/delete")
    def delete_subscription(subscription_id: int):
        sub = core.unsubscribe(subscription_id)
        flash(f"Unsubscribed from {sub.title}.", "ok")
        return redirect(url_for("subscriptions"))

    @app.post("/subscriptions/<int:subscription_id>/catchup")
    def catchup_subscription(subscription_id: int):
        n = core.mark_all_read(subscription_id)
        flash(f"Marked {n} item(s) as read.", "ok")
        return redirect(url_for("subscription_detail", subscription_id=subscription_id))

    @app.get("/items/<int:item_id>")
    def item_detail(item_id: int):
        item = core.get_item(item_id)
        if not item.is_read:
            item = core.mark_read(item_id, True)
        return render_template("item.html", item=item)

    @app.post("/items/<int:item_id>/unread")
    def mark_unread(item_id: int):
        core.mark_read(item_id, False)
        return redirect(url_for("item_detail", item_id=item_id))

    @app.post("/items/<int:item_id>/star")
    def star_item(item_id: int):
        core.toggle_star(item_id)
        return redirect(request.referrer or url_for("item_detail", item_id=item_id))

    @app.post("/refresh")
    def refresh_all():
        results = core.refresh()
        total = sum(count for _, count in results)
        flash(f"Refreshed {len(results)} feed(s), {total} new item(s).", "ok")
        return redirect(request.referrer or url_for("inbox"))

    @app.post("/catchup")
    def catchup_all():
        n = core.mark_all_read()
        flash(f"Marked {n} item(s) as read.", "ok")
        return redirect(url_for("inbox"))

    @app.post("/demo")
    def load_demo():
        loaded = core.load_demo()
        if loaded:
            flash(f"Loaded {len(loaded)} demo feed(s).", "ok")
        else:
            flash("Demo feeds were already installed.", "ok")
        return redirect(url_for("inbox"))

    @app.get("/add")
    def add_form():
        return render_template("add.html")

    return app
