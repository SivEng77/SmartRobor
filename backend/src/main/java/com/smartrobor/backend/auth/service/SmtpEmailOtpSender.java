package com.smartrobor.backend.auth.service;

import com.smartrobor.backend.auth.config.AuthOtpProperties;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.mail.MailException;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.stereotype.Component;

@Component
@ConditionalOnProperty(name = "app.auth.otp.delivery-mode", havingValue = "smtp", matchIfMissing = true)
public class SmtpEmailOtpSender implements EmailOtpSender {

    private static final Logger log = LoggerFactory.getLogger(SmtpEmailOtpSender.class);

    private final JavaMailSender mailSender;
    private final AuthOtpProperties otpProperties;

    public SmtpEmailOtpSender(JavaMailSender mailSender, AuthOtpProperties otpProperties) {
        this.mailSender = mailSender;
        this.otpProperties = otpProperties;
    }

    @Override
    public void sendRegistrationOtp(
            String recipientEmail,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    ) {
        boolean isKhmer = "km".equalsIgnoreCase(languagePreference);
        int expiryMinutes = Math.max(1, (int) Math.ceil(expirySeconds / 60.0));
        String subject = isKhmer
                ? "SmartRobor - លេខកូដផ្ទៀងផ្ទាត់អ៊ីមែលរបស់អ្នក"
                : "SmartRobor - Your Email Verification Code";
        String body = isKhmer
                ? buildKhmerRegistrationBody(fullName, otpCode, expiryMinutes)
                : buildEnglishRegistrationBody(fullName, otpCode, expiryMinutes);

        dispatch(recipientEmail, subject, body, "registration");
    }

    @Override
    public void sendPasswordResetOtp(
            String recipientEmail,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    ) {
        boolean isKhmer = "km".equalsIgnoreCase(languagePreference);
        int expiryMinutes = Math.max(1, (int) Math.ceil(expirySeconds / 60.0));
        String subject = isKhmer
                ? "SmartRobor - លេខកូដកំណត់ពាក្យសម្ងាត់ឡើងវិញ"
                : "SmartRobor - Your Password Reset Code";
        String body = isKhmer
                ? buildKhmerResetBody(fullName, otpCode, expiryMinutes)
                : buildEnglishResetBody(fullName, otpCode, expiryMinutes);

        dispatch(recipientEmail, subject, body, "password reset");
    }

    private void dispatch(String recipientEmail, String subject, String body, String purpose) {
        SimpleMailMessage message = new SimpleMailMessage();
        message.setFrom(otpProperties.getFromAddress());
        message.setTo(recipientEmail);
        message.setSubject(subject);
        message.setText(body);

        try {
            mailSender.send(message);
        } catch (MailException ex) {
            // Never log raw OTP or recipient secrets.
            log.warn("Failed to deliver {} OTP email via SMTP ({})", purpose, ex.getClass().getSimpleName());
            throw new ServiceUnavailableException("Unable to send verification email right now. Please try again.");
        }
    }

    private String buildKhmerRegistrationBody(String fullName, String otpCode, int expiryMinutes) {
        return "សួស្តី " + fullName + ",\n\n"
                + "សូមប្រើលេខកូដផ្ទៀងផ្ទាត់ 6 ខ្ទង់ខាងក្រោមដើម្បីបញ្ចប់ការបង្កើតគណនី SmartRobor របស់អ្នក៖\n\n"
                + "    " + otpCode + "\n\n"
                + "លេខកូដនេះនឹងផុតកំណត់ក្នុងរយៈពេល " + expiryMinutes + " នាទី។\n"
                + "ប្រសិនបើអ្នកមិនបានស្នើសុំបង្កើតគណនីនេះទេ សូមព្រងើយកន្តើយចំពោះអ៊ីមែលនេះ។\n\n"
                + "សូមអរគុណ,\nក្រុមការងារ SmartRobor";
    }

    private String buildEnglishRegistrationBody(String fullName, String otpCode, int expiryMinutes) {
        return "Hello " + fullName + ",\n\n"
                + "Please use the 6-digit verification code below to complete your SmartRobor registration:\n\n"
                + "    " + otpCode + "\n\n"
                + "This code expires in " + expiryMinutes + " minutes.\n"
                + "If you did not request this account, you can safely ignore this email.\n\n"
                + "Thank you,\nSmartRobor Team";
    }

    private String buildKhmerResetBody(String fullName, String otpCode, int expiryMinutes) {
        return "សួស្តី " + fullName + ",\n\n"
                + "សូមប្រើលេខកូដផ្ទៀងផ្ទាត់ 6 ខ្ទង់ខាងក្រោមដើម្បីកំណត់ពាក្យសម្ងាត់ SmartRobor របស់អ្នកឡើងវិញ៖\n\n"
                + "    " + otpCode + "\n\n"
                + "លេខកូដនេះនឹងផុតកំណត់ក្នុងរយៈពេល " + expiryMinutes + " នាទី។\n"
                + "ប្រសិនបើអ្នកមិនបានស្នើសុំកំណត់ពាក្យសម្ងាត់ឡើងវិញទេ សូមព្រងើយកន្តើយចំពោះអ៊ីមែលនេះ។\n\n"
                + "សូមអរគុណ,\nក្រុមការងារ SmartRobor";
    }

    private String buildEnglishResetBody(String fullName, String otpCode, int expiryMinutes) {
        return "Hello " + fullName + ",\n\n"
                + "Please use the 6-digit verification code below to reset your SmartRobor password:\n\n"
                + "    " + otpCode + "\n\n"
                + "This code expires in " + expiryMinutes + " minutes.\n"
                + "If you did not request a password reset, you can safely ignore this email.\n\n"
                + "Thank you,\nSmartRobor Team";
    }
}
