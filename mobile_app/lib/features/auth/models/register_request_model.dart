/// Immutable payload sent when creating a new SmartRobor account.
class RegisterRequestModel {
  const RegisterRequestModel({
    required this.fullName,
    required this.identifier,
    required this.password,
    required this.agreedToTerms,
  });

  final String fullName;
  final String identifier;
  final String password;
  final bool agreedToTerms;
}
