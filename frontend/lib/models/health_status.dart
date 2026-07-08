class HealthStatus {
  const HealthStatus({
    required this.status,
    required this.service,
    required this.database,
    required this.apiPrefix,
  });

  final String status;
  final String service;
  final String database;
  final String apiPrefix;

  factory HealthStatus.fromJson(Map<String, dynamic> json) {
    return HealthStatus(
      status: json['status'] as String? ?? 'unknown',
      service: json['service'] as String? ?? 'unknown',
      database: json['database'] as String? ?? 'unknown',
      apiPrefix: json['api_prefix'] as String? ?? '/api',
    );
  }
}
