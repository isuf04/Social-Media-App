"""Email notification service — uses Gmail SMTP (free 500/day)."""

from django.conf import settings
from django.core.mail import send_mail
import logging

logger = logging.getLogger(__name__)


def _send(subject, message, recipient_email):
    """Send one email; silently log failures so they never crash a request."""
    if not settings.EMAIL_HOST_USER:
        return  # Email not configured — skip silently
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=False,
        )
    except Exception as exc:
        logger.warning("Email send failed to %s: %s", recipient_email, exc)


def send_new_follower_email(recipient, actor):
    _send(
        subject=f"MiniSocial — {actor.username} started following you",
        message=(
            f"Hi {recipient.username},\n\n"
            f"{actor.username} started following you on MiniSocial.\n\n"
            f"View their profile: {settings.FRONTEND_URL}/users/{actor.id}\n\n"
            "— MiniSocial"
        ),
        recipient_email=recipient.email,
    )


def send_new_like_email(recipient, actor, post):
    _send(
        subject=f"MiniSocial — {actor.username} liked your post",
        message=(
            f"Hi {recipient.username},\n\n"
            f"{actor.username} liked your post: \"{post.caption[:60]}\"\n\n"
            f"View post: {settings.FRONTEND_URL}/\n\n"
            "— MiniSocial"
        ),
        recipient_email=recipient.email,
    )


def send_new_comment_email(recipient, actor, post, comment_text):
    _send(
        subject=f"MiniSocial — {actor.username} commented on your post",
        message=(
            f"Hi {recipient.username},\n\n"
            f"{actor.username} commented: \"{comment_text[:100]}\"\n\n"
            f"View post: {settings.FRONTEND_URL}/\n\n"
            "— MiniSocial"
        ),
        recipient_email=recipient.email,
    )


def send_follow_request_email(recipient, actor):
    _send(
        subject=f"MiniSocial — {actor.username} wants to follow you",
        message=(
            f"Hi {recipient.username},\n\n"
            f"{actor.username} sent you a follow request.\n\n"
            f"Go to MiniSocial to approve or reject: {settings.FRONTEND_URL}/notifications\n\n"
            "— MiniSocial"
        ),
        recipient_email=recipient.email,
    )
