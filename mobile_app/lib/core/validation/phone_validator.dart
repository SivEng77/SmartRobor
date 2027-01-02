/// Cambodian phone number validator and normalizer matching backend
/// `PhoneNumberNormalizer` (canonical PlasGate format: `855XXXXXXXX` /
/// `855XXXXXXXXX` without a leading `+`).
class PhoneValidator {
  const PhoneValidator._();

  static final RegExp _canonicalPattern = RegExp(r'^855[1-9]\d{7,8}$');
  static final RegExp _separatorsPattern = RegExp(r'[\s\-().]');
  static final RegExp _digitsOnlyPattern = RegExp(r'^\d+$');

  /// Returns canonical `855...` digits if [raw] is a valid Cambodian number,
  /// or `null` otherwise.
  static String? normalize(String raw) {
    final trimmed = raw.trim();
    if (trimmed.isEmpty) {
      return null;
    }
    var cleaned = trimmed.replaceAll(_separatorsPattern, '');
    if (cleaned.startsWith('+')) {
      cleaned = cleaned.substring(1);
    }
    if (cleaned.isEmpty || !_digitsOnlyPattern.hasMatch(cleaned)) {
      return null;
    }
    // Strip redundant trunk 0 after country code (e.g., +855 012 345 678).
    if (cleaned.startsWith('8550')) {
      cleaned = '855${cleaned.substring(4)}';
    } else if (cleaned.startsWith('0')) {
      cleaned = '855${cleaned.substring(1)}';
    }
    if (!_canonicalPattern.hasMatch(cleaned)) {
      return null;
    }
    return cleaned;
  }

  static bool isValid(String raw) => normalize(raw) != null;

  /// Formats a canonical or raw Cambodian phone number for UI display
  /// (e.g., `85512345678` -> `+855 12 345 678`).
  static String formatDisplay(String rawOrCanonical) {
    final canonical = normalize(rawOrCanonical);
    if (canonical == null) {
      return rawOrCanonical;
    }
    final local = canonical.substring(3);
    if (local.length == 8) {
      return '+855 ${local.substring(0, 2)} ${local.substring(2, 5)} ${local.substring(5)}';
    }
    return '+855 ${local.substring(0, 2)} ${local.substring(2, 5)} ${local.substring(5)}';
  }
}
