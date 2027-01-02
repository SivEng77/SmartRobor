/// Shared client-side email validator aligned with SmartRobor's backend
/// Hibernate Validator `9.1.6.Final` (`@NotBlank @Email @Size(max = 255)`)
/// contract.
///
/// Intentional client-side guards that are stricter than Hibernate `@Email`:
/// - Requires unquoted ASCII RFC 5322 `atext` local parts (still accepts `'`,
///   `+`, `.`, `_`, `-`, and other standard printable special characters).
/// - Requires ASCII DNS hostnames with at least two labels and a 2-63 letter
///   TLD (rejecting `user@localhost`, IP-literal domains like
///   `user@[127.0.0.1]`, quoted local parts, and 1-character TLDs).
class EmailValidator {
  const EmailValidator._();

  static const int maxLocalPartLength = 64;
  static const int maxDomainLabelLength = 63;
  static const int maxTotalLength = 255;

  // Matches Hibernate Validator's unquoted ASCII LOCAL_PART_ATOM while
  // forbidding leading, trailing, and consecutive dots.
  static final RegExp _localPartPattern = RegExp(
    r"^[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*$",
  );

  // Matches ASCII DNS hostname labels (1-63 chars, no leading/trailing dash).
  static final RegExp _domainLabelPattern = RegExp(
    r'^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$',
  );

  static final RegExp _tldPattern = RegExp(r'^[A-Za-z]{2,63}$');

  /// Validates [value] without trimming so server response parsers reject
  /// leading/trailing whitespace instead of silently repairing malformed data.
  /// UI ViewModels should explicitly trim user input before calling this.
  static bool isValid(String value) {
    if (value.isEmpty || value.length > maxTotalLength) {
      return false;
    }
    final atIndex = value.indexOf('@');
    if (atIndex <= 0 || atIndex != value.lastIndexOf('@')) {
      return false;
    }

    final localPart = value.substring(0, atIndex);
    final domainPart = value.substring(atIndex + 1);
    if (localPart.length > maxLocalPartLength || domainPart.isEmpty) {
      return false;
    }
    if (!_localPartPattern.hasMatch(localPart)) {
      return false;
    }

    final labels = domainPart.split('.');
    if (labels.length < 2) {
      return false;
    }
    for (final label in labels) {
      if (label.isEmpty ||
          label.length > maxDomainLabelLength ||
          !_domainLabelPattern.hasMatch(label)) {
        return false;
      }
    }
    return _tldPattern.hasMatch(labels.last);
  }
}
