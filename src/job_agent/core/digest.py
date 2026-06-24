"""Render and send the email digest of top-ranked new jobs."""

from __future__ import annotations

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from jinja2 import Template

from ..config import Env
from .models import Job

log = logging.getLogger(__name__)

TEMPLATE = Template(
    """
<html><body style="font-family:-apple-system,Segoe UI,Arial,sans-serif;color:#222">
  <h2>{{ jobs|length }} new job match{{ 'es' if jobs|length != 1 else '' }}</h2>
  {% for j in jobs %}
  <div style="border:1px solid #e2e2e2;border-radius:8px;padding:12px 16px;margin:10px 0">
    <div style="font-size:17px;font-weight:600">
      <a href="{{ j.url }}" style="color:#1a56db;text-decoration:none">{{ j.title }}</a>
      <span style="float:right;background:{{ color(j.score) }};color:#fff;
            border-radius:12px;padding:2px 10px;font-size:13px">{{ j.score }}</span>
    </div>
    <div style="color:#555;margin:4px 0">
      {{ j.company }} &middot; {{ j.location }}
      {%- if j.salary_min or j.salary_max %} &middot;
        {{ j.salary_min|int if j.salary_min }}-{{ j.salary_max|int if j.salary_max }}
        {{ j.currency or '' }}{% endif %}
      &middot; <span style="color:#888">{{ j.source }}</span>
    </div>
    <div style="margin:6px 0"><b>Why:</b> {{ j.reasons }}</div>
    {% if j.concerns %}<div style="color:#a15c00"><b>Watch:</b> {{ j.concerns }}</div>{% endif %}
  </div>
  {% endfor %}
  <p style="color:#999;font-size:12px">Sent by job-agent.</p>
</body></html>
"""
)


def _color(score: int | None) -> str:
    s = score or 0
    if s >= 80:
        return "#16a34a"
    if s >= 60:
        return "#ca8a04"
    return "#6b7280"


def render(jobs: list[Job]) -> str:
    return TEMPLATE.render(jobs=jobs, color=_color)


def send(jobs: list[Job], env: Env) -> None:
    if not jobs:
        log.info("no jobs to send; skipping email")
        return
    if not (env.smtp_host and env.smtp_user and env.smtp_password and env.digest_to):
        log.warning("SMTP not configured; printing digest instead")
        print(render(jobs))
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"{len(jobs)} new job matches"
    msg["From"] = env.digest_from or env.smtp_user
    msg["To"] = env.digest_to
    msg.attach(MIMEText(render(jobs), "html"))

    with smtplib.SMTP(env.smtp_host, env.smtp_port) as server:
        server.starttls()
        server.login(env.smtp_user, env.smtp_password)
        server.send_message(msg)
    log.info("sent digest with %d jobs to %s", len(jobs), env.digest_to)
