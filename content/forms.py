import zipfile
from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError

from .models import JobApplication


MAX_RESUME_SIZE = 5 * 1024 * 1024
MAX_DOCX_UNCOMPRESSED_SIZE = 50 * 1024 * 1024
MAX_DOCX_FILES = 1_000
OLE_COMPOUND_FILE_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


class JobApplicationForm(forms.ModelForm):
    # A hidden field gives basic bot protection without collecting extra user data.
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = JobApplication
        fields = ("applicant_name", "applicant_email", "phone", "cover_letter", "resume")
        widgets = {
            "applicant_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "applicant_email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"autocomplete": "tel"}),
            "cover_letter": forms.Textarea(attrs={"rows": 6}),
            "resume": forms.ClearableFileInput(attrs={"accept": ".pdf,.doc,.docx"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("website"):
            raise ValidationError("Unable to submit this application.")
        return cleaned_data

    def clean_resume(self):
        resume = self.cleaned_data.get("resume")
        if not resume:
            return resume

        extension = Path(resume.name).suffix.lower()
        if extension not in {".pdf", ".doc", ".docx"}:
            raise ValidationError("Upload a PDF, DOC, or DOCX resume.")
        if resume.size > MAX_RESUME_SIZE:
            raise ValidationError("The resume must be 5 MB or smaller.")

        try:
            signature = resume.read(8)
            resume.seek(0)

            if extension == ".pdf" and not signature.startswith(b"%PDF-"):
                raise ValidationError("The uploaded file is not a valid PDF.")
            if extension == ".doc" and signature != OLE_COMPOUND_FILE_SIGNATURE:
                raise ValidationError("The uploaded file is not a valid DOC document.")
            if extension == ".docx":
                self._validate_docx(resume, signature)
        finally:
            resume.seek(0)

        return resume

    @staticmethod
    def _validate_docx(resume, signature):
        if not signature.startswith(b"PK"):
            raise ValidationError("The uploaded file is not a valid DOCX document.")

        try:
            with zipfile.ZipFile(resume) as document:
                entries = document.infolist()
                names = set(document.namelist())
        except (OSError, zipfile.BadZipFile):
            raise ValidationError("The uploaded file is not a valid DOCX document.")

        if len(entries) > MAX_DOCX_FILES:
            raise ValidationError("The DOCX document contains too many files.")
        if sum(entry.file_size for entry in entries) > MAX_DOCX_UNCOMPRESSED_SIZE:
            raise ValidationError("The DOCX document expands to an unsafe size.")
        if any(entry.flag_bits & 0x1 for entry in entries):
            raise ValidationError("Password-protected DOCX files are not supported.")
        if {"[Content_Types].xml", "word/document.xml"} - names:
            raise ValidationError("The uploaded file is not a valid DOCX document.")
