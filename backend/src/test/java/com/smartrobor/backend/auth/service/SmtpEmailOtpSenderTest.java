package com.smartrobor.backend.auth.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.verify;

import com.smartrobor.backend.auth.config.AuthOtpProperties;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.mail.MailSendException;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;

@ExtendWith(MockitoExtension.class)
class SmtpEmailOtpSenderTest {

    @Mock
    private JavaMailSender mailSender;

    private SmtpEmailOtpSender sender;

    @BeforeEach
    void setUp() {
        AuthOtpProperties properties = new AuthOtpProperties();
        properties.setFromAddress("no-reply@smartrobor.local");
        sender = new SmtpEmailOtpSender(mailSender, properties);
    }

    @Test
    void sendsKhmerVerificationEmailWithOtpCodeAndExpiry() {
        sender.sendRegistrationOtp("sokha@example.com", "Sokha", "482910", "km", 180);

        ArgumentCaptor<SimpleMailMessage> captor = ArgumentCaptor.forClass(SimpleMailMessage.class);
        verify(mailSender).send(captor.capture());

        SimpleMailMessage message = captor.getValue();
        assertThat(message.getFrom()).isEqualTo("no-reply@smartrobor.local");
        assertThat(message.getTo()).containsExactly("sokha@example.com");
        assertThat(message.getSubject()).contains("លេខកូដផ្ទៀងផ្ទាត់អ៊ីមែល");
        assertThat(message.getText()).contains("482910").contains("3 នាទី").contains("Sokha");
    }

    @Test
    void sendsEnglishVerificationEmailWithOtpCodeAndExpiry() {
        sender.sendRegistrationOtp("owner@example.com", "Dara", "123456", "en", 180);

        ArgumentCaptor<SimpleMailMessage> captor = ArgumentCaptor.forClass(SimpleMailMessage.class);
        verify(mailSender).send(captor.capture());

        SimpleMailMessage message = captor.getValue();
        assertThat(message.getSubject()).contains("Verification Code");
        assertThat(message.getText()).contains("123456").contains("3 minutes").contains("Dara");
    }

    @Test
    void mapsMailExceptionToServiceUnavailableException() {
        doThrow(new MailSendException("connection refused")).when(mailSender).send(any(SimpleMailMessage.class));

        assertThatThrownBy(() -> sender.sendRegistrationOtp("owner@example.com", "Dara", "123456", "en", 180))
                .isInstanceOf(ServiceUnavailableException.class)
                .hasMessageContaining("Unable to send verification email");
    }

    @Test
    void sendsKhmerAndEnglishPasswordResetEmails() {
        sender.sendPasswordResetOtp("sokha@example.com", "Sokha", "778899", "km", 180);
        sender.sendPasswordResetOtp("owner@example.com", "Dara", "112233", "en", 180);

        ArgumentCaptor<SimpleMailMessage> captor = ArgumentCaptor.forClass(SimpleMailMessage.class);
        verify(mailSender, org.mockito.Mockito.times(2)).send(captor.capture());

        SimpleMailMessage khmer = captor.getAllValues().get(0);
        assertThat(khmer.getSubject()).contains("កំណត់ពាក្យសម្ងាត់ឡើងវិញ");
        assertThat(khmer.getText()).contains("778899").contains("3 នាទី");

        SimpleMailMessage english = captor.getAllValues().get(1);
        assertThat(english.getSubject()).contains("Password Reset Code");
        assertThat(english.getText()).contains("112233").contains("3 minutes");
    }
}
