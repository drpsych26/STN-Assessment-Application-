import 'dart:convert';

import 'transport.dart';

/// Public crisis-directory adapter. No bearer token or client identity is sent.
class CrisisResourcesApi {
  CrisisResourcesApi({required this.baseUri, required this.transport}) {
    if (baseUri.scheme != 'https' || baseUri.host.isEmpty) {
      throw ArgumentError.value(baseUri, 'baseUri', 'An HTTPS API origin is required.');
    }
  }

  final Uri baseUri;
  final ApiTransport transport;

  Future<Map<String, dynamic>> load(String? regionId) async {
    final segments = [
      ...baseUri.pathSegments.where((segment) => segment.isNotEmpty),
      'v1',
      'public',
      'crisis-resources',
    ];
    final uri = baseUri.replace(
      pathSegments: segments,
      queryParameters: regionId == null || regionId.isEmpty
          ? null
          : {'region': regionId},
      fragment: '',
    );
    final response = await transport.send(
      'GET',
      uri,
      headers: const {'Accept': 'application/json'},
    );
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw CrisisResourcesApiException(response.statusCode);
    }
    final decoded = jsonDecode(response.body);
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('The crisis directory response must be a JSON object.');
    }
    return decoded;
  }
}

class CrisisResourcesApiException implements Exception {
  const CrisisResourcesApiException(this.statusCode);
  final int statusCode;

  @override
  String toString() => 'Crisis directory request failed ($statusCode).';
}
