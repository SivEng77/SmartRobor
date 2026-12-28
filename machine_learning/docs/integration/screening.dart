class Option {
  final String category, name, nameKm;
  final double suitability;
  final List<String> limitations;
  Option.fromJson(Map<String, dynamic> j)
      : category = j['category'] as String,
        name = j['business_name'] as String,
        nameKm = j['business_name_km'] as String,
        suitability = (j['suitability_score'] as num).toDouble(),
        limitations = List<String>.from(j['limitations']);
}
class Screening {
  final String status, currency;
  final List<Option> choices;
  Screening.fromJson(Map<String, dynamic> j)
      : status = j['status'] as String,
        currency = j['currency'] as String,
        choices = (j['recommendations'] as List)
            .map((v) => Option.fromJson(v as Map<String, dynamic>)).toList();
}