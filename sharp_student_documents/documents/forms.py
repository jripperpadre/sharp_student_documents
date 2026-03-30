# documents/forms.py
from django import forms
from .models import Document, Category
from .models import RefundRequest

class DocumentUploadForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = [
            'title', 'description', 'file', 'price', 'category', 
            'document_type', 'academic_level', 'subject', 'course_code',
            'isbn', 'author', 'university', 'year', 'tags',
            'license_type', 'license_note',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Provide a detailed description of your document...'}),
            'document_type': forms.Select(attrs={'class': 'form-select'}),
            'academic_level': forms.Select(attrs={'class': 'form-select'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'tags': forms.TextInput(attrs={'placeholder': 'math, calculus, exam, study guide'}),
            'year': forms.NumberInput(attrs={'placeholder': '2024'}),
            'price': forms.NumberInput(attrs={'step': '0.01', 'placeholder': '9.99'}),
            'license_type': forms.Select(attrs={'class': 'form-select'}),
            'license_note': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional: add extra usage terms...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.all().order_by('name')
        self.fields['category'].empty_label = "Select a category"

    def clean_file(self):
        """Validate file size and type"""
        file = self.cleaned_data.get('file')
        if file:
            # Check file size (10MB limit)
            max_size = 10 * 1024 * 1024  # 10MB in bytes
            if file.size > max_size:
                raise forms.ValidationError(
                    f'File size is too large. Maximum size is 10MB. '
                    f'Your file is {file.size / (1024*1024):.1f}MB.'
                )
            
            # Check file type
            allowed_types = [
                'application/pdf',
                'application/msword',
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                'application/vnd.ms-powerpoint',
                'application/vnd.openxmlformats-officedocument.presentationml.presentation',
                'text/plain',
            ]
            
            if file.content_type not in allowed_types:
                raise forms.ValidationError(
                    'Invalid file type. Please upload PDF, Word, PowerPoint, or Text files only.'
                )
        
        return file

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = [
            'title', 'description', 'file', 'price', 'category', 
            'document_type', 'academic_level', 'subject', 'course_code',
            'isbn', 'author', 'university', 'year', 'tags',
            'license_type', 'license_note',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Provide a detailed description of your document...'}),
            'document_type': forms.Select(attrs={'class': 'form-select'}),
            'academic_level': forms.Select(attrs={'class': 'form-select'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'tags': forms.TextInput(attrs={'placeholder': 'math, calculus, exam, study guide'}),
            'year': forms.NumberInput(attrs={'placeholder': '2024'}),
            'price': forms.NumberInput(attrs={'step': '0.01', 'placeholder': '9.99'}),
            'license_type': forms.Select(attrs={'class': 'form-select'}),
            'license_note': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional: add extra usage terms...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.all().order_by('name')
        self.fields['category'].empty_label = "Select a category"

        # Explicitly ensure optional metadata fields are not required in the UI.
        for optional_field in ["isbn", "author", "university", "subject", "course_code", "tags", "year", "license_note"]:
            if optional_field in self.fields:
                self.fields[optional_field].required = False

    def clean_file(self):
        """Validate file size and type"""
        file = self.cleaned_data.get('file')
        if file:
            # Check file size (10MB limit)
            max_size = 10 * 1024 * 1024  # 10MB in bytes
            if file.size > max_size:
                raise forms.ValidationError(
                    f'File size is too large. Maximum size is 10MB. '
                    f'Your file is {file.size / (1024*1024):.1f}MB.'
                )
            
            # Check file type
            allowed_types = [
                'application/pdf',
                'application/msword',
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                'application/vnd.ms-powerpoint',
                'application/vnd.openxmlformats-officedocument.presentationml.presentation',
                'text/plain',
            ]
            
            if file.content_type not in allowed_types:
                raise forms.ValidationError(
                    f'File type {file.content_type} is not allowed. '
                    f'Allowed types: PDF, Word, PowerPoint, and Text files.'
                )
        
        return file

    def clean_tags(self):
        """Clean and validate tags"""
        tags = self.cleaned_data.get('tags', '')
        if tags:
            # Convert to lowercase and remove extra spaces
            tag_list = [tag.strip().lower() for tag in tags.split(',') if tag.strip()]
            self.cleaned_data['tags'] = ', '.join(tag_list)
        return tags

    def clean_isbn(self):
        """Validate ISBN format"""
        isbn = self.cleaned_data.get('isbn', '')
        if isbn:
            # Remove hyphens and spaces for validation
            isbn_clean = isbn.replace('-', '').replace(' ', '')
            if len(isbn_clean) not in [10, 13] and not isbn_clean.isdigit():
                raise forms.ValidationError("ISBN must be 10 or 13 digits")
        return isbn

    def clean_year(self):
        """Validate year"""
        year = self.cleaned_data.get('year')
        if year and (year < 1900 or year > 2030):
            raise forms.ValidationError("Year must be between 1900 and 2030")
        return year


# Alias for backward compatibility
DocumentUploadForm = DocumentForm


class DocumentSearchForm(forms.Form):
    """Advanced search form for documents"""
    
    SEARCH_TYPES = [
        ('all', 'All Fields'),
        ('title', 'Title Only'),
        ('content', 'Content Only'),
        ('tags', 'Tags Only'),
        ('author', 'Author Only'),
        ('isbn', 'ISBN Only'),
    ]

    query = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search documents...',
            'class': 'form-control-lg'
        })
    )
    
    search_type = forms.ChoiceField(
        choices=SEARCH_TYPES,
        initial='all',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        empty_label="All Categories",
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    document_type = forms.ChoiceField(
        choices=[('', 'All Types')] + Document.DOCUMENT_TYPES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    academic_level = forms.ChoiceField(
        choices=[('', 'All Levels')] + Document.ACADEMIC_LEVELS,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    subject = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g., Mathematics, Biology',
            'class': 'form-control'
        })
    )
    
    course_code = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g., MATH101, BIO202',
            'class': 'form-control'
        })
    )
    
    isbn = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'ISBN (10 or 13 digits)',
            'class': 'form-control'
        })
    )
    
    author = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Author or professor name',
            'class': 'form-control'
        })
    )
    university = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'University or institution',
            'class': 'form-control'
        })
    )
    
    year_min = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'placeholder': 'From year',
            'class': 'form-control',
            'min': 1900,
            'max': 2030
        })
    )
    
    year_max = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'placeholder': 'To year',
            'class': 'form-control',
            'min': 1900,
            'max': 2030
        })
    )
    
    price_min = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'placeholder': 'Min price',
            'class': 'form-control',
            'step': '0.01',
            'min': '0'
        })
    )
    
    price_max = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'placeholder': 'Max price',
            'class': 'form-control',
            'step': '0.01',
            'min': '0'
        })
    )
    
    tags = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g., math, calculus, exam',
            'class': 'form-control'
        })
    )
    
    sort_by = forms.ChoiceField(
        choices=[
            ('-created_at', 'Newest First'),
            ('created_at', 'Oldest First'),
            ('price', 'Price: Low to High'),
            ('-price', 'Price: High to Low'),
            ('title', 'Title: A-Z'),
            ('-title', 'Title: Z-A'),
            ('rating', 'Highest Rated'),
            ('-rating', 'Lowest Rated'),
        ],
        initial='-created_at',
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class RefundRequestForm(forms.ModelForm):
    class Meta:
        model = RefundRequest
        fields = ["reason", "details"]
        widgets = {
            "reason": forms.Select(attrs={"class": "form-select"}),
            "details": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": "Describe the problem...",
                }
            ),
        }
