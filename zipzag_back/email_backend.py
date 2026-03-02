import ssl
from django.core.mail.backends.smtp import EmailBackend


class UnsafeEmailBackend(EmailBackend):
    def open(self):
        if self.connection:
            return False

        try:
            # 👇 создаём небезопасный SSL-контекст
            custom_context = ssl._create_unverified_context()

            # 👇 инициализируем SMTP-соединение вручную
            self.connection = self.connection_class(
                self.host,
                self.port,
                timeout=self.timeout,
                context=custom_context,
            )

            if self.username and self.password:
                self.connection.login(self.username, self.password)

            return True
        except Exception:
            if not self.fail_silently:
                raise
            return False