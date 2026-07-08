import 'dart:convert';

import 'package:http/http.dart' as http;

import '../models/health_status.dart';

class ApiClient {
  ApiClient({
    required this.baseUrl,
    http.Client? httpClient,
  }) : _httpClient = httpClient ?? http.Client();

  factory ApiClient.fromEnvironment() {
    return ApiClient(
      baseUrl: const String.fromEnvironment(
        'API_BASE_URL',
        defaultValue: 'http://localhost:8000/api',
      ),
    );
  }

  final String baseUrl;
  final http.Client _httpClient;

  Future<HealthStatus> fetchHealth() async {
    final response = await _httpClient.get(_healthUri());

    if (response.statusCode != 200) {
      throw const ApiException('Health check failed');
    }

    return HealthStatus.fromJson(
      jsonDecode(response.body) as Map<String, dynamic>,
    );
  }

  Uri _healthUri() {
    final normalized = baseUrl.endsWith('/')
        ? baseUrl.substring(0, baseUrl.length - 1)
        : baseUrl;
    final rootUrl = normalized.endsWith('/api')
        ? normalized.substring(0, normalized.length - 4)
        : normalized;

    return Uri.parse('$rootUrl/health');
  }
}

class ApiException implements Exception {
  const ApiException(this.message);

  final String message;

  @override
  String toString() => message;
}
