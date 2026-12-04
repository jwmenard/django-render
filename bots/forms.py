import hmac
from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm


class InviteSignupForm(UserCreationForm):
    invite_code = forms.CharField(
        max_length=64,
        help_text="Ask the MindBin owner for the group invite code.",
    )

    def clean_invite_code(self):
        code = self.cleaned_data.get("invite_code", "").strip()
        expected = settings.INVITE_CODE
        if not expected or not hmac.compare_digest(code, expected):
            raise forms.ValidationError("Invalid invite code.")
        return code
