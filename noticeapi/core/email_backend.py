import smtplib
import ssl
from django.core.mail.backends.smtp import EmailBackend as SMTPBackend
from django.conf import settings

class CustomSMTPBackend(SMTPBackend):
    def open(self):
        if self.connection:
            return False
        
        try:
            # Create SSL context that doesn't verify certificates
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            if self.use_tls:
                self.connection = smtplib.SMTP(self.host, self.port, timeout=self.timeout)
                self.connection.starttls(context=context)
            elif self.use_ssl:
                self.connection = smtplib.SMTP_SSL(self.host, self.port, timeout=self.timeout, context=context)
            else:
                self.connection = smtplib.SMTP(self.host, self.port, timeout=self.timeout)
            
            if self.username and self.password:
                self.connection.login(self.username, self.password)
            return True
        except Exception as e:
            if not self.fail_silently:
                raise e
            return False 