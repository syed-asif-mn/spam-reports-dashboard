import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from faker import Faker
from app.models.contact import Contact
from app.models.spam import spamRecord
from app.models.user import User
from app.models.interaction import Interaction, InteractionType

fake = Faker()

class Command(BaseCommand):

    def handle(self, *args, **kwargs):
        self.populate_database()

    def create_sample_user(self):
        first_name = fake.first_name()
        last_name = fake.last_name()
        phone_number = fake.phone_number()[:10]
        password = fake.password()
        email = fake.email() if random.choice([True, False]) else None
        user = User.objects.create_user(
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            password=password,
            email=email
        )
        return user

    def create_sample_contact(self, user):
        first_name = fake.first_name()
        last_name = fake.last_name()
        phone_number = fake.phone_number()[:10]
        contact = Contact.objects.create(
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            created_by=user,
            updated_by=user
        )
        return contact

    def create_sample_spam(self, phone_number, user):
        description = random.choice([
            "Tried to sell fake insurance",
            "Claimed to be from IRS",
            "Bank account scam attempt",
            "Asked for personal information",
            "Suspicious investment opportunity",
            "Unwanted marketing calls",
            "Aggressive sales tactics",
            "Phishing attempt"
        ])
        spam = spamRecord.objects.create(
            phone_number=phone_number,
            reported_by=user,
            created_by=user,
            updated_by=user,
            description=description
        )
        return spam

    def create_test_user(self, first_name, last_name, phone_number, password="password123", email=None):
        user = User.objects.create_user(
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            password=password,
            email=email
        )
        return user

    def create_sample_interaction(self, initiator, receiver_phone, interaction_type=None, days_ago=None):
        if not interaction_type:
            interaction_type = random.choice([InteractionType.CALL, InteractionType.MESSAGE])
        
        created_at = timezone.now()
        if days_ago:
            created_at = created_at - timedelta(days=days_ago)
        
        interaction = Interaction.objects.create(
            initiator=initiator,
            receiver_phone=receiver_phone,
            type=interaction_type,
            duration=random.randint(30, 300) if interaction_type == InteractionType.CALL else None,
            message_content=fake.sentence() if interaction_type == InteractionType.MESSAGE else None,
            created_at=created_at,
            created_by=initiator,
            updated_by=initiator
        )
        return interaction

    def populate_database(self, num_users=10, max_contacts_per_user=5, max_spam_per_user=3):
        User.objects.all().delete()
        Contact.objects.all().delete()
        spamRecord.objects.all().delete()
        Interaction.objects.all().delete()
        
        # Create John Doe as our test user
        john_doe = self.create_test_user(
            first_name="John",
            last_name="Doe",
            phone_number="1234567890",
            email="john@example.com",
            password="securepass123"
        )

        # Create some test spam records reported by John Doe
        test_scammer_numbers = [
            "9876598765",  # Multiple reports for this number
            "8765432109",
            "7654321098"
        ]
        
        # Create test contacts for John Doe
        test_contact_numbers = [
            "1987654321",
            "2345678901",
            "3456789012"
        ]
        
        for phone in test_contact_numbers:
            contact = self.create_sample_contact(john_doe)
            contact.phone_number = phone
            contact.save()
            
            # Create interactions with each contact
            for days_ago in range(1, 6):  # Last 5 days
                interaction_type = random.choice([InteractionType.CALL, InteractionType.MESSAGE])
                self.create_sample_interaction(john_doe, phone, interaction_type, days_ago)

        # Create spam reports
        for phone_number in test_scammer_numbers:
            # Create only one report per number since we have a unique constraint
            self.create_sample_spam(phone_number, john_doe)

        # Create other random users
        users = [john_doe]  # Include John Doe in our users list
        for _ in range(num_users):
            user = self.create_sample_user()
            users.append(user)

        # Create contacts and interactions for users
        for user in users:
            if user != john_doe:  # Skip John Doe as we already created his test data
                num_contacts = random.randint(1, max_contacts_per_user)
                for _ in range(num_contacts):
                    contact = self.create_sample_contact(user)
                    # Create some interactions with this contact
                    for _ in range(random.randint(1, 5)):
                        days_ago = random.randint(0, 30)
                        self.create_sample_interaction(user, contact.phone_number, days_ago=days_ago)

        # Create additional spam reports from random users
        for user in users:
            if user != john_doe:  # Skip John Doe as we already created his reports
                num_spam = random.randint(1, max_spam_per_user)
                for _ in range(num_spam):
                    # Generate unique spam numbers for each user to avoid unique constraint
                    phone_number = fake.phone_number()[:10]
                    self.create_sample_spam(phone_number, user)

