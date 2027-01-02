import 'package:get/get.dart';

/// Localized UI copy for English (US) and Khmer (KH).
class AppTranslations extends Translations {
  @override
  Map<String, Map<String, String>> get keys => {
    'en_US': {
      'app_name': 'SmartRobor',
      'onboarding_1_title': 'Connect and grow together',
      'onboarding_1_desc':
          'Customers find products, suppliers reach more businesses, all through one simple link.',
      'tour_1_title': 'Plan Your Business\nwith reliable AI',
      'tour_1_desc':
          'Describe your idea and get a ready-to-use business plan, market research and budget in minutes.',
      'tour_2_title': 'Create a Roadmap\nto Launch',
      'tour_2_desc':
          'Get a step-by-step launch checklist with milestones, timelines and cost estimates for your business.',
      'tour_3_title': 'Open Your Shop\nand Reach Customers',
      'tour_3_desc':
          'Create your shop, list your products or services, and let customers contact you directly through your links.',
      'tour_4_title': 'Track Sales\nand Grow',
      'tour_4_desc':
          'See orders, revenue and stock in one place, and use clear insights to grow with confidence.',
      'next': 'Next',
      'back': 'Back',
      'skip': 'Skip',
      'skip_to_homepage': 'Skip to Homepage',
      'get_started': 'Get Started',
      'login_title': 'Welcome back',
      'login_subtitle': 'Log in to manage your plan, shop and sales.',
      'login_identifier_label': 'Email or phone number',
      'login_identifier_hint': 'Enter email or phone',
      'login_password_label': 'Password',
      'login_password_hint': 'Enter your password',
      'login_show_password': 'Show password',
      'login_hide_password': 'Hide password',
      'login_remember_me': 'Remember me',
      'login_forgot_password': 'Forgot password?',
      'login_button': 'Log in',
      'login_or_continue_with': 'or continue with',
      'login_google': 'Google',
      'login_telegram': 'Telegram',
      'login_new_to_app': 'New to SmartRobor?',
      'login_create_account': 'Create account',
      'login_error_title': 'Log in failed',
      'login_error_identifier_required':
          'Please enter your email or phone number.',
      'login_error_identifier_invalid':
          'Enter a valid email or Cambodian phone number.',
      'login_error_password_required': 'Please enter your password.',
      'login_success_message': 'Signed in successfully.',
      'login_google_success': 'Google sign-in ready (demo mode).',
      'login_telegram_success': 'Telegram sign-in ready (demo mode).',
      'login_coming_soon': 'This screen will be available soon.',
      'register_title': 'Create your\naccount',
      'register_subtitle': 'Start planning or selling in\nminutes.',
      'register_name_label': 'Full name',
      'register_name_hint': 'Enter your full name',
      'register_identifier_label': 'Email or phone number',
      'register_identifier_hint': 'Enter email or phone',
      'register_password_hint': 'At least 8 characters',
      'register_terms_label': 'I agree to the Terms and Privacy Policy',
      'register_button': 'Create Account',
      'register_already_have_account': 'Already have an account?',
      'register_error_title': 'Registration failed',
      'register_error_name_required': 'Please enter your full name.',
      'register_error_name_short': 'Full name must be at least 2 characters.',
      'register_error_identifier_required':
          'Please enter your email or phone number.',
      'register_error_identifier_invalid':
          'Enter a valid email or Cambodian phone number.',
      'register_error_email_required': 'Please enter your email address.',
      'register_error_email_invalid': 'Enter a valid email address.',
      'register_error_email_exists':
          'An account with this email already exists.',
      'register_error_phone_exists':
          'An account with this phone number already exists.',
      'register_error_server':
          'Could not send verification code. Please try again.',
      'register_error_password_short':
          'Password must be at least 8 characters.',
      'register_error_terms_required':
          'Please agree to the Terms and Privacy Policy.',
      'register_success_message': 'Account verified and created.',
      'login_error_invalid_credentials':
          'Invalid email, phone number, or password.',
      'auth_error_network':
          'Cannot connect to SmartRobor server. Please check your network.',
      'auth_error_timeout': 'Request timed out. Please try again.',
      'auth_error_session_expired':
          'Your session has expired. Please sign in again.',
      'auth_error_forbidden': 'This account is not permitted to sign in.',
      'auth_error_service_unavailable':
          'Verification service is temporarily unavailable. Please try again.',
      'auth_error_unexpected_response': 'Unexpected response from the server.',
      'forgot_password_title': 'Forgot password?',
      'forgot_password_subtitle': 'No worries, we got you.',
      'forgot_password_identifier_hint': 'Email or phone number',
      'forgot_password_send_code': 'Send code',
      'forgot_password_error_server':
          'Could not send reset code. Please try again.',
      'reset_password_error_failed':
          'Could not reset password. Please try again.',
      'reset_password_error_session_expired':
          'Your reset session has expired. Please request a new code.',
      'verification_title': 'Verification',
      'verification_subtitle': 'Enter the code to continue',
      'verification_default_target': 'your email address',
      'verification_sent_to': 'We sent a code to\n@target',
      'verification_expires_in': 'Code expires in @time',
      'verification_expired': 'Code expired',
      'verification_did_not_receive': 'Don’t receive the code?',
      'verification_send_again': 'Send Again',
      'verification_send_again_in': 'Send Again (@time)',
      'verification_error_wrong_code': 'Wrong code, try again.',
      'verification_error_expired':
          'Code expired. Tap Send Again for a new code.',
      'verification_error_too_many_attempts':
          'Too many attempts or requests. Please wait and try again.',
      'verification_error_resend_failed':
          'Could not resend verification code. Please try again.',
      'verification_banner_title': 'Check your email',
      'verification_banner_body':
          'If an account exists for this email, the code is on its way.',
      'verification_register_banner_body':
          'We sent a 6-digit verification code to confirm your email.',
      'verification_sms_banner_title': 'Check your SMS',
      'verification_sms_banner_body':
          'If a verified account matches this phone number, the SMS code is on its way.',
      'verification_sms_register_banner_body':
          'We sent a 6-digit verification code via SMS to confirm your phone number.',
      'verification_success_message': 'Code verified successfully.',
      'reset_password_title': 'Set new password',
      'reset_password_subtitle': 'Choose a strong password for your account',
      'reset_new_password_hint': 'New Password',
      'reset_confirm_password_hint': 'Confirm Password',
      'reset_password_button': 'Reset password',
      'reset_back_to_sign_in': 'Back to sign in',
      'reset_error_password_required': 'Please enter a new password.',
      'reset_error_password_long': 'Password must not exceed 72 UTF-8 bytes.',
      'reset_error_confirm_required': 'Please confirm your password.',
      'reset_error_password_mismatch': 'Passwords do not match, try again.',
      'password_changed_title': 'Password Changed!',
      'password_changed_subtitle': 'Your account is ready to use again',
      'password_changed_description':
          'Your password has been reset successfully.',
      'home_title': 'Welcome to SmartRobor',
      'home_subtitle': 'Your account is verified and signed in.',
      'home_label_name': 'Full name',
      'home_label_email': 'Verified email',
      'home_label_phone': 'Phone number',
      'home_phone_verified_tag': 'Verified',
      'home_label_role': 'Account role',
      'home_label_status': 'Status',
      'home_refresh_profile': 'Refresh profile',
      'home_sign_out': 'Sign out',
      'home_profile_refreshed': 'Profile refreshed from server.',
      'home_profile_refresh_failed':
          'Could not refresh profile. Please try again.',
    },
    'km_KH': {
      'app_name': 'SmartRobor',
      'onboarding_1_title': 'ភ្ជាប់ទំនាក់ទំនង និងរីកចម្រើនជាមួយគ្នា',
      'onboarding_1_desc':
          'អតិថិជនស្វែងរកផលិតផល អ្នកផ្គត់ផ្គង់ឈានទៅដល់អាជីវកម្មកាន់តែច្រើន តាមរយៈតំណភ្ជាប់តែមួយ។',
      'tour_1_title': 'រៀបចំផែនការអាជីវកម្ម\nជាមួយ AI ដែលទុកចិត្តបាន',
      'tour_1_desc':
          'ពិពណ៌នាគំនិតរបស់អ្នក និងទទួលបានផែនការអាជីវកម្ម ការស្រាវជ្រាវទីផ្សារ និងថវិកាក្នុងរយៈពេលប៉ុន្មាននាទី។',
      'tour_2_title': 'បង្កើតផែនទីបង្ហាញផ្លូវ\nដើម្បីចាប់ផ្តើម',
      'tour_2_desc':
          'ទទួលបានបញ្ជីត្រួតពិនិត្យតាមជំហាន ជាមួយគោលដៅ ពេលវេលា និងការប៉ាន់ស្មានថ្លៃដើមសម្រាប់អាជីវកម្មរបស់អ្នក។',
      'tour_3_title': 'បើកហាងរបស់អ្នក\nនិងឈានទៅដល់អតិថិជន',
      'tour_3_desc':
          'បង្កើតហាងរបស់អ្នក ចុះបញ្ជីផលិតផល ឬសេវាកម្ម និងអនុញ្ញាតឱ្យអតិថិជនទាក់ទងអ្នកដោយផ្ទាល់តាមតំណភ្ជាប់។',
      'tour_4_title': 'តាមដានការលក់\nនិងរីកចម្រើន',
      'tour_4_desc':
          'មើលការបញ្ជាទិញ ចំណូល និងស្តុកនៅកន្លែងតែមួយ និងប្រើទិន្នន័យច្បាស់លាស់ដើម្បីរីកចម្រើនដោយទំនុកចិត្ត។',
      'next': 'បន្ទាប់',
      'back': 'ត្រឡប់ក្រោយ',
      'skip': 'រំលង',
      'skip_to_homepage': 'រំលងទៅទំព័រដើម',
      'get_started': 'ចាប់ផ្តើម',
      'login_title': 'សូមស្វាគមន៍ត្រឡប់មកវិញ',
      'login_subtitle': 'ចូលគណនីដើម្បីគ្រប់គ្រងផែនការ ហាង និងការលក់របស់អ្នក។',
      'login_identifier_label': 'អ៊ីមែល ឬលេខទូរស័ព្ទ',
      'login_identifier_hint': 'បញ្ចូលអ៊ីមែល ឬលេខទូរស័ព្ទ',
      'login_password_label': 'ពាក្យសម្ងាត់',
      'login_password_hint': 'បញ្ចូលពាក្យសម្ងាត់របស់អ្នក',
      'login_show_password': 'បង្ហាញពាក្យសម្ងាត់',
      'login_hide_password': 'លាក់ពាក្យសម្ងាត់',
      'login_remember_me': 'ចងចាំខ្ញុំ',
      'login_forgot_password': 'ភ្លេចពាក្យសម្ងាត់?',
      'login_button': 'ចូលគណនី',
      'login_or_continue_with': 'ឬបន្តជាមួយ',
      'login_google': 'Google',
      'login_telegram': 'Telegram',
      'login_new_to_app': 'ថ្មីចំពោះ SmartRobor?',
      'login_create_account': 'បង្កើតគណនី',
      'login_error_title': 'ការចូលគណនីបរាជ័យ',
      'login_error_identifier_required':
          'សូមបញ្ចូលអ៊ីមែល ឬលេខទូរស័ព្ទរបស់អ្នក។',
      'login_error_identifier_invalid':
          'សូមបញ្ចូលអ៊ីមែល ឬលេខទូរស័ព្ទកម្ពុជាឱ្យបានត្រឹមត្រូវ។',
      'login_error_password_required': 'សូមបញ្ចូលពាក្យសម្ងាត់របស់អ្នក។',
      'login_success_message': 'បានចូលគណនីដោយជោគជ័យ។',
      'login_google_success': 'Google រួចរាល់សម្រាប់ចូលគណនី (សាកល្បង)។',
      'login_telegram_success': 'Telegram រួចរាល់សម្រាប់ចូលគណនី (សាកល្បង)។',
      'login_coming_soon': 'ទំព័រនេះនឹងមានឆាប់ៗនេះ។',
      'register_title': 'បង្កើតគណនី\nរបស់អ្នក',
      'register_subtitle':
          'ចាប់ផ្តើមរៀបចំផែនការ ឬលក់\nក្នុងរយៈពេលប៉ុន្មាននាទី។',
      'register_name_label': 'ឈ្មោះពេញ',
      'register_name_hint': 'បញ្ចូលឈ្មោះពេញរបស់អ្នក',
      'register_identifier_label': 'អ៊ីមែល ឬលេខទូរស័ព្ទ',
      'register_identifier_hint': 'បញ្ចូលអ៊ីមែល ឬលេខទូរស័ព្ទ',
      'register_password_hint': 'យ៉ាងតិច ៨ តួអក្សរ',
      'register_terms_label': 'ខ្ញុំយល់ព្រមតាមលក្ខខណ្ឌ និងគោលការណ៍ឯកជនភាព',
      'register_button': 'បង្កើតគណនី',
      'register_already_have_account': 'មានគណនីរួចហើយមែនទេ?',
      'register_error_title': 'ការបង្កើតគណនីបរាជ័យ',
      'register_error_name_required': 'សូមបញ្ចូលឈ្មោះពេញរបស់អ្នក។',
      'register_error_name_short': 'ឈ្មោះពេញត្រូវមានយ៉ាងតិច ២ តួអក្សរ។',
      'register_error_identifier_required':
          'សូមបញ្ចូលអ៊ីមែល ឬលេខទូរស័ព្ទរបស់អ្នក។',
      'register_error_identifier_invalid':
          'សូមបញ្ចូលអ៊ីមែល ឬលេខទូរស័ព្ទកម្ពុជាឱ្យបានត្រឹមត្រូវ។',
      'register_error_email_required': 'សូមបញ្ចូលអ៊ីមែលរបស់អ្នក។',
      'register_error_email_invalid': 'សូមបញ្ចូលអ៊ីមែលឱ្យបានត្រឹមត្រូវ។',
      'register_error_email_exists': 'អ៊ីមែលនេះមានគណនីរួចហើយ។',
      'register_error_phone_exists': 'លេខទូរស័ព្ទនេះមានគណនីរួចហើយ។',
      'register_error_server':
          'មិនអាចផ្ញើលេខកូដផ្ទៀងផ្ទាត់បានទេ។ សូមព្យាយាមម្តងទៀត។',
      'register_error_password_short': 'ពាក្យសម្ងាត់ត្រូវមានយ៉ាងតិច ៨ តួអក្សរ។',
      'register_error_terms_required':
          'សូមយល់ព្រមតាមលក្ខខណ្ឌ និងគោលការណ៍ឯកជនភាព។',
      'register_success_message': 'បានផ្ទៀងផ្ទាត់ និងបង្កើតគណនីដោយជោគជ័យ។',
      'login_error_invalid_credentials':
          'អ៊ីមែល លេខទូរស័ព្ទ ឬពាក្យសម្ងាត់មិនត្រឹមត្រូវ។',
      'auth_error_network':
          'មិនអាចភ្ជាប់ទៅម៉ាស៊ីនបម្រើ SmartRobor បានទេ។ សូមពិនិត្យបណ្តាញរបស់អ្នក។',
      'auth_error_timeout': 'ការតភ្ជាប់អស់ពេលកំណត់។ សូមព្យាយាមម្តងទៀត។',
      'auth_error_session_expired':
          'វគ្គចូលប្រើរបស់អ្នកបានផុតកំណត់។ សូមចូលគណនីម្តងទៀត។',
      'auth_error_forbidden': 'គណនីនេះមិនអនុញ្ញាតឱ្យចូលប្រើប្រាស់ទេ។',
      'auth_error_service_unavailable':
          'សេវាផ្ញើលេខកូដផ្ទៀងផ្ទាត់កំពុងមានបញ្ហា។ សូមព្យាយាមម្តងទៀត។',
      'auth_error_unexpected_response':
          'ទទួលបានការឆ្លើយតបមិនត្រឹមត្រូវពីម៉ាស៊ីនបម្រើ។',
      'forgot_password_title': 'ភ្លេចពាក្យសម្ងាត់?',
      'forgot_password_subtitle': 'កុំបារម្ភ យើងជួយអ្នកបាន។',
      'forgot_password_identifier_hint': 'អ៊ីមែល ឬលេខទូរស័ព្ទ',
      'forgot_password_send_code': 'ផ្ញើលេខកូដ',
      'forgot_password_error_server':
          'មិនអាចផ្ញើលេខកូដកំណត់ពាក្យសម្ងាត់បានទេ។ សូមព្យាយាមម្តងទៀត។',
      'reset_password_error_failed':
          'មិនអាចកំណត់ពាក្យសម្ងាត់ឡើងវិញបានទេ។ សូមព្យាយាមម្តងទៀត។',
      'reset_password_error_session_expired':
          'វគ្គកំណត់ពាក្យសម្ងាត់បានផុតកំណត់។ សូមស្នើសុំលេខកូដថ្មី។',
      'verification_title': 'ផ្ទៀងផ្ទាត់',
      'verification_subtitle': 'បញ្ចូលលេខកូដដើម្បីបន្ត',
      'verification_default_target': 'អ៊ីមែលរបស់អ្នក',
      'verification_sent_to': 'យើងបានផ្ញើលេខកូដទៅ\n@target',
      'verification_expires_in': 'លេខកូដផុតកំណត់ក្នុង @time',
      'verification_expired': 'លេខកូដបានផុតកំណត់',
      'verification_did_not_receive': 'មិនបានទទួលលេខកូដមែនទេ?',
      'verification_send_again': 'ផ្ញើម្តងទៀត',
      'verification_send_again_in': 'ផ្ញើម្តងទៀត (@time)',
      'verification_error_wrong_code': 'លេខកូដមិនត្រឹមត្រូវ សូមព្យាយាមម្តងទៀត។',
      'verification_error_expired': 'លេខកូដផុតកំណត់ហើយ។ សូមចុចផ្ញើម្តងទៀត។',
      'verification_error_too_many_attempts':
          'ព្យាយាម ឬស្នើសុំច្រើនដងពេក។ សូមរង់ចាំបន្តិចរួចព្យាយាមម្តងទៀត។',
      'verification_error_resend_failed':
          'មិនអាចផ្ញើលេខកូដម្តងទៀតបានទេ។ សូមព្យាយាមម្តងទៀត។',
      'verification_banner_title': 'ពិនិត្យអ៊ីមែលរបស់អ្នក',
      'verification_banner_body':
          'ប្រសិនបើមានគណនីសម្រាប់អ៊ីមែលនេះ លេខកូដកំពុងផ្ញើទៅអ្នកហើយ។',
      'verification_register_banner_body':
          'យើងបានផ្ញើលេខកូដ ៦ ខ្ទង់ដើម្បីបញ្ជាក់អ៊ីមែលរបស់អ្នក។',
      'verification_sms_banner_title': 'ពិនិត្យសារ SMS របស់អ្នក',
      'verification_sms_banner_body':
          'ប្រសិនបើមានគណនីដែលបានផ្ទៀងផ្ទាត់លេខនេះ លេខកូដ SMS កំពុងផ្ញើទៅអ្នកហើយ។',
      'verification_sms_register_banner_body':
          'យើងបានផ្ញើលេខកូដ ៦ ខ្ទង់តាម SMS ដើម្បីបញ្ជាក់លេខទូរស័ព្ទរបស់អ្នក។',
      'verification_success_message': 'ផ្ទៀងផ្ទាត់លេខកូដដោយជោគជ័យ។',
      'reset_password_title': 'កំណត់ពាក្យសម្ងាត់ថ្មី',
      'reset_password_subtitle':
          'ជ្រើសរើសពាក្យសម្ងាត់រឹងមាំសម្រាប់គណនីរបស់អ្នក',
      'reset_new_password_hint': 'ពាក្យសម្ងាត់ថ្មី',
      'reset_confirm_password_hint': 'បញ្ជាក់ពាក្យសម្ងាត់',
      'reset_password_button': 'កំណត់ពាក្យសម្ងាត់ឡើងវិញ',
      'reset_back_to_sign_in': 'ត្រឡប់ទៅចូលគណនី',
      'reset_error_password_required': 'សូមបញ្ចូលពាក្យសម្ងាត់ថ្មី។',
      'reset_error_password_long': 'ពាក្យសម្ងាត់មិនត្រូវលើស ៧២ UTF-8 bytes ទេ។',
      'reset_error_confirm_required': 'សូមបញ្ជាក់ពាក្យសម្ងាត់របស់អ្នក។',
      'reset_error_password_mismatch':
          'ពាក្យសម្ងាត់បញ្ជាក់មិនត្រឹមត្រូវ សូមព្យាយាមម្តងទៀត។',
      'password_changed_title': 'បានប្តូរពាក្យសម្ងាត់!',
      'password_changed_subtitle': 'គណនីរបស់អ្នករួចរាល់សម្រាប់ប្រើម្តងទៀត',
      'password_changed_description':
          'ពាក្យសម្ងាត់របស់អ្នកត្រូវបានកំណត់ឡើងវិញដោយជោគជ័យ។',
      'home_title': 'សូមស្វាគមន៍មកកាន់ SmartRobor',
      'home_subtitle': 'គណនីរបស់អ្នកត្រូវបានផ្ទៀងផ្ទាត់ និងចូលប្រើរួចហើយ។',
      'home_label_name': 'ឈ្មោះពេញ',
      'home_label_email': 'អ៊ីមែលដែលបានផ្ទៀងផ្ទាត់',
      'home_label_phone': 'លេខទូរស័ព្ទ',
      'home_phone_verified_tag': 'បានផ្ទៀងផ្ទាត់',
      'home_label_role': 'តួនាទីគណនី',
      'home_label_status': 'ស្ថានភាព',
      'home_refresh_profile': 'ទាញព័ត៌មានគណនីឡើងវិញ',
      'home_sign_out': 'ចាកចេញ',
      'home_profile_refreshed': 'បានធ្វើបច្ចុប្បន្នភាពព័ត៌មានគណនី។',
      'home_profile_refresh_failed':
          'មិនអាចទាញព័ត៌មានគណនីបានទេ។ សូមព្យាយាមម្តងទៀត។',
    },
  };
}
