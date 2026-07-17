"""Forms for the API client CRUD screens and the request runner."""
import json

from django import forms

from apps.integrations.models import ApiClient, BackoffStrategyChoices, HttpMethod


class JSONTextField(forms.CharField):
    """A textarea that parses/validates JSON and returns a Python object."""

    widget = forms.Textarea(attrs={"rows": 4, "class": "form-control code", "spellcheck": "false"})

    def __init__(self, *args, expect="object", **kwargs):
        self.expect = expect  # "object" or "any"
        kwargs.setdefault("required", False)
        super().__init__(*args, **kwargs)

    def prepare_value(self, value):
        if isinstance(value, (dict, list)):
            return json.dumps(value, indent=2)
        return value

    def clean(self, value):
        value = (value or "").strip()
        if not value:
            return {} if self.expect == "object" else None
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise forms.ValidationError(f"Invalid JSON: {exc}") from exc
        if self.expect == "object" and not isinstance(parsed, dict):
            raise forms.ValidationError("Expected a JSON object (key/value map).")
        return parsed


class ApiClientForm(forms.ModelForm):
    headers = JSONTextField(
        expect="object", required=False,
        help_text='Default headers as a JSON object, e.g. {"Accept": "application/json"}.',
    )

    class Meta:
        model = ApiClient
        fields = [
            "name", "base_url", "auth_type", "auth_key", "auth_key_name",
            "auth_username", "auth_password", "headers", "timeout",
            "retry_count", "backoff_strategy", "backoff_factor", "is_active", "notes",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Stripe (live)"}),
            "base_url": forms.URLInput(attrs={"class": "form-control", "placeholder": "https://api.example.com"}),
            "auth_type": forms.Select(attrs={"class": "form-select", "data-role": "auth-type"}),
            "auth_key": forms.TextInput(attrs={"class": "form-control", "placeholder": "sk_live_… / token"}),
            "auth_key_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "X-API-Key"}),
            "auth_username": forms.TextInput(attrs={"class": "form-control"}),
            "auth_password": forms.PasswordInput(attrs={"class": "form-control"}, render_value=True),
            "timeout": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 300}),
            "retry_count": forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 10}),
            "backoff_strategy": forms.Select(attrs={"class": "form-select"}),
            "backoff_factor": forms.NumberInput(attrs={"class": "form-control", "step": "0.1", "min": 0}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def clean(self):
        cleaned = super().clean()
        auth_type = cleaned.get("auth_type")
        if auth_type in ("api_key", "bearer") and not cleaned.get("auth_key"):
            self.add_error("auth_key", "This auth type requires a key/token value.")
        if auth_type == "basic" and not cleaned.get("auth_username"):
            self.add_error("auth_username", "Basic auth requires a username.")
        return cleaned


class RequestRunnerForm(forms.Form):
    """Ad-hoc request builder used on the Request Runner page."""

    client = forms.ModelChoiceField(
        queryset=ApiClient.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    method = forms.ChoiceField(
        choices=HttpMethod.choices,
        initial=HttpMethod.GET,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    endpoint = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "/v1/resource"}),
        help_text="Path appended to the client's base URL (or a full URL).",
    )
    query_params = JSONTextField(expect="object", required=False, help_text='e.g. {"page": 1, "limit": 20}')
    headers = JSONTextField(expect="object", required=False, help_text='Extra headers as JSON.')
    body = JSONTextField(expect="any", required=False, help_text="JSON request body (POST/PUT/PATCH).")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Show inactive clients too, but label them so it's obvious.
        self.fields["client"].queryset = ApiClient.objects.all().order_by("name")
