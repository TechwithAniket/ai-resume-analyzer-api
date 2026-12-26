import re

def clean_text(text):
    """Cleans raw resume or JD text while preserving key tech terms."""
    text = text.lower()

    # 1. Remove URLs and email addresses (noise for skill matching)
    text = re.sub(r'http\S+|www\S+', ' ', text)
    text = re.sub(r'\S+@\S+', ' ', text)

    # 2. Protect special-character tech skills before stripping punctuation
    tech_replacements = {
        r'c\+\+': ' cpp ',
        r'c#': ' csharp ',
        r'\.net': ' dotnet ',
        r'node\.js': ' nodejs ',
        r'react\.js': ' reactjs ',
        r'next\.js': ' nextjs ',
    }
    for pattern, replacement in tech_replacements.items():
        text = re.sub(pattern, replacement, text)

    # 3. Strip all remaining special characters and extra whitespace
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()

    return text


if __name__ == "__main__":
    sample = "Experienced in C++, C#, Node.js, Python, and C. Contact: dev@mail.com"
    print("BEFORE:", sample)
    print("AFTER: ", clean_text(sample))