from django import forms


class StyledFormMixin:
    """Барлық форма өрістеріне бірдей CSS класын қосады."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "checkbox")
            else:
                css = widget.attrs.get("class", "")
                widget.attrs["class"] = (css + " input").strip()
