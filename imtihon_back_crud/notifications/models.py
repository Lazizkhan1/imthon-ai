from django.db import models


class Notification(models.Model):
    message = models.TextField(verbose_name="Сообщение")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    attachment = models.FileField(
        upload_to="notifications/attachments",
        blank=True,
        null=True,
        verbose_name="Вложение",
    )
    url = models.URLField(blank=True, null=True, verbose_name="Ссылка")

    class Meta:
        verbose_name = "Уведомление"
        verbose_name_plural = "Уведомления"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Уведомление #{self.id} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
