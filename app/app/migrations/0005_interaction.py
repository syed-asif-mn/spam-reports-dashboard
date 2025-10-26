from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0004_trigram_extension'),
    ]

    operations = [
        migrations.CreateModel(
            name='Interaction',
            fields=[
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created Date')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Updated Date')),
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('receiver_phone', models.CharField(max_length=10)),
                ('type', models.CharField(choices=[('CALL', 'Call'), ('MESSAGE', 'Message'), ('SPAM_REPORT', 'Spam Report')], max_length=20)),
                ('metadata', models.JSONField(default=dict)),
                ('duration', models.PositiveIntegerField(blank=True, null=True)),
                ('message_content', models.TextField(blank=True, null=True)),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='created_interactions', to='app.user')),
                ('initiator', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='initiated_interactions', to='app.user')),
                ('receiver_user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='received_interactions', to='app.user')),
                ('updated_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='updated_interactions', to='app.user')),
            ],
            options={
                'abstract': False,
            },
        ),
        migrations.AddIndex(
            model_name='interaction',
            index=models.Index(fields=['type', '-created_at'], name='app_interac_type_882cad_idx'),
        ),
        migrations.AddIndex(
            model_name='interaction',
            index=models.Index(fields=['initiator', '-created_at'], name='app_interac_initiat_d35d31_idx'),
        ),
        migrations.AddIndex(
            model_name='interaction',
            index=models.Index(fields=['receiver_user', '-created_at'], name='app_interac_receive_e2c3f4_idx'),
        ),
        migrations.AddIndex(
            model_name='interaction',
            index=models.Index(fields=['receiver_phone', '-created_at'], name='app_interac_receive_f4a582_idx'),
        ),
        migrations.AddIndex(
            model_name='interaction',
            index=models.Index(fields=['type', 'initiator', '-created_at'], name='app_interac_type_in_c4f3e2_idx'),
        ),
        migrations.AddIndex(
            model_name='interaction',
            index=models.Index(fields=['type', 'receiver_phone', '-created_at'], name='app_interac_type_re_a2b1c3_idx'),
        ),
        migrations.AddConstraint(
            model_name='interaction',
            constraint=models.CheckConstraint(check=models.Q(('receiver_user__isnull', False), ('receiver_phone__isnull', False), _connector='OR'), name='interaction_has_receiver'),
        ),
    ]