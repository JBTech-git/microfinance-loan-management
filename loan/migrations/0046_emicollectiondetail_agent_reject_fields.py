from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("loan", "0045_customeraccount"),
    ]

    operations = [
        migrations.AddField(
            model_name="emicollectiondetail",
            name="agent_reject_reason",
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="emicollectiondetail",
            name="agent_rejected_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="emicollectiondetail",
            name="rejected_by_agent",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="emi_rejections_made",
                to="agent.agent",
            ),
        ),
    ]
