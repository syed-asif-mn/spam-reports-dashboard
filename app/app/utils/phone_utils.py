import re

def standardize_phone_number(phone_number: str) -> str:
    """
    Standardize phone numbers by:
    1. Removing any non-digit characters
    2. Removing country code prefix if present (+91, 91, 0091 etc)
    3. Ensuring exactly 10 digits
    """
    # Remove all non-digit characters
    cleaned = re.sub(r'\D', '', phone_number)
    
    # If length > 10, assume it includes country code and take last 10 digits
    if len(cleaned) > 10:
        cleaned = cleaned[-10:]
    
    # Validate length
    if len(cleaned) != 10:
        raise ValueError("Phone number must be exactly 10 digits")
        
    return cleaned

def validate_phone_number(phone_number: str) -> bool:
    """
    Validate that the phone number is valid:
    1. Must be exactly 10 digits after standardization
    2. Must not start with 0
    """
    try:
        standardized = standardize_phone_number(phone_number)
        return bool(re.match(r'^[1-9]\d{9}$', standardized))
    except ValueError:
        return False