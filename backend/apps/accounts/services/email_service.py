import html
import logging
from functools import lru_cache
from string import Template
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)

# Registry storing recent codes in memory for local testing / test verification
LATEST_SENT_CODES = {}


def _record_local_code(category: str, identifier: str, code: str):
    key = f"{category}:{identifier.lower()}"
    LATEST_SENT_CODES[key] = code
    logger.info(f"[EMAIL SERVICE - LOCAL LOG] {category} for {identifier}: {code}")


def get_latest_code(category: str, identifier: str) -> str | None:
    return LATEST_SENT_CODES.get(f"{category}:{identifier.lower()}")


@lru_cache(maxsize=1)
def _load_otp_template() -> Template:
    template_path = settings.BASE_DIR / "templates" / "emails" / "otp_email.html"
    return Template(template_path.read_text(encoding="utf-8"))


def _render_otp_html(
    *,
    subject: str,
    badge: str,
    title: str,
    intro: str,
    code_label: str,
    code: str,
    expiry_note: str,
    security_note: str,
    is_token: bool = False,
) -> str:
    code_style = (
        "font-size:15px;letter-spacing:0.04em;"
        if is_token
        else "font-size:32px;letter-spacing:0.22em;"
    )
    return _load_otp_template().safe_substitute(
        subject=html.escape(subject),
        badge=html.escape(badge),
        title=html.escape(title),
        intro=html.escape(intro),
        code_label=html.escape(code_label),
        code=html.escape(code),
        code_style=code_style,
        expiry_note=html.escape(expiry_note),
        security_note=html.escape(security_note),
    )


def _send_templated_email(
    *,
    category: str,
    recipient: str,
    code: str,
    subject: str,
    badge: str,
    title: str,
    intro: str,
    code_label: str,
    expiry_note: str,
    security_note: str,
    plain_message: str,
    is_token: bool = False,
) -> bool:
    """Render shared OTP/token HTML template and deliver via Django's mail backend."""
    _record_local_code(category, recipient, code)
    html_message = _render_otp_html(
        subject=subject,
        badge=badge,
        title=title,
        intro=intro,
        code_label=code_label,
        code=code,
        expiry_note=expiry_note,
        security_note=security_note,
        is_token=is_token,
    )
    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
            html_message=html_message,
        )
        return True
    except Exception as e:
        logger.warning(f"Failed to send {category} email to {recipient}: {e}")
        return False


def send_verification_email(email: str, code: str) -> bool:
    return _send_templated_email(
        category="verification",
        recipient=email,
        code=code,
        subject="Your Verification Code — InterviewPrep",
        badge="Account Verification",
        title="Verify your email address",
        intro="Welcome to InterviewPrep! Enter the one-time verification code below to activate your student account.",
        code_label="Verification Code",
        expiry_note="This code expires in 15 minutes.",
        security_note="If you did not create an account on InterviewPrep, you can safely ignore this email.",
        plain_message=(
            "Welcome to InterviewPrep!\n\n"
            f"Your one-time verification code is: {code}\n\n"
            "This code expires in 15 minutes.\n"
            "If you did not create an account, please disregard this email."
        ),
    )


def send_password_reset_email(email: str, code: str) -> bool:
    return _send_templated_email(
        category="password_reset",
        recipient=email,
        code=code,
        subject="Password Reset Code — InterviewPrep",
        badge="Security Reset",
        title="Reset your password",
        intro="We received a request to reset your InterviewPrep password. Use the code below to continue.",
        code_label="Reset Code",
        expiry_note="This code expires in 15 minutes.",
        security_note="If you did not request a password reset, no changes have been made to your account.",
        plain_message=(
            "You requested to reset your password.\n\n"
            f"Your verification code is: {code}\n\n"
            "This code expires in 15 minutes.\n"
            "If you did not request a password reset, your account remains secure."
        ),
    )


def send_email_change_verification(new_email: str, code: str) -> bool:
    return _send_templated_email(
        category="email_change",
        recipient=new_email,
        code=code,
        subject="Verify Your New Email Address — InterviewPrep",
        badge="Email Update",
        title="Confirm your new email address",
        intro="You requested to link this email address to your InterviewPrep account. Enter the code below to confirm.",
        code_label="Confirmation Code",
        expiry_note="This code expires in 15 minutes.",
        security_note="If you did not request an email change, please disregard this email.",
        plain_message=(
            "You requested to update your email address.\n\n"
            f"Your verification code is: {code}\n\n"
            "This code expires in 15 minutes."
        ),
    )


def send_admin_invitation_email(email: str, invite_token: str) -> bool:
    return _send_templated_email(
        category="admin_invitation",
        recipient=email,
        code=invite_token,
        subject="Administrator Invitation — InterviewPrep",
        badge="Admin Onboarding",
        title="You're invited as an Administrator",
        intro="You have been invited to join InterviewPrep as an Administrator. Use the security token below in the onboarding portal.",
        code_label="Invitation Token",
        expiry_note="This invitation expires in 48 hours.",
        security_note="Do not share this token with anyone else.",
        plain_message=(
            "You have been invited to join InterviewPrep as an Administrator.\n\n"
            f"Your invitation security token is: {invite_token}\n\n"
            "This invitation expires in 48 hours."
        ),
        is_token=True,
    )


def send_two_factor_code_email(email: str, code: str) -> bool:
    return _send_templated_email(
        category="two_factor",
        recipient=email,
        code=code,
        subject="Admin Two-Factor Security Code — InterviewPrep",
        badge="Admin 2FA",
        title="Two-factor authentication code",
        intro="A sign-in attempt was made to your Administrator account. Enter this 6-digit security code to complete login.",
        code_label="2FA Security Code",
        expiry_note="This code expires in 5 minutes.",
        security_note="If this sign-in attempt was not made by you, change your password immediately.",
        plain_message=(
            "A login attempt was made to your Administrator account.\n\n"
            f"Your two-factor verification code is: {code}\n\n"
            "This code expires in 5 minutes."
        ),
    )
