import 'package:flutter_test/flutter_test.dart';
import 'package:supportive_therapy_network/api/transport.dart';
import 'package:supportive_therapy_network/api/crisis_resources_api.dart';

class FakeTransport implements ApiTransport {
  FakeTransport(this.response);
  final ApiResponse response;
  Uri? requestedUri;
  Map<String, String>? requestedHeaders;
  String? requestedMethod;

  @override
  Future<ApiResponse> send(String method, Uri url,
      {Map<String, String> headers = const {}, String? body}) async {
    requestedMethod = method;
    requestedUri = url;
    requestedHeaders = headers;
    return response;
  }
}

void main() {
  test('loads the public directory without sending an access token', () async {
    final transport = FakeTransport(const ApiResponse(200, '{"schema":"stn-crisis-resources/1"}'));
    final api = CrisisResourcesApi(
      baseUri: Uri.parse('https://api.example.nz/service/'),
      transport: transport,
    );
    final result = await api.load('auckland');

    expect(result['schema'], 'stn-crisis-resources/1');
    expect(transport.requestedMethod, 'GET');
    expect(transport.requestedUri!.path, '/service/v1/public/crisis-resources');
    expect(transport.requestedUri!.queryParameters['region'], 'auckland');
    expect(transport.requestedHeaders, {'Accept': 'application/json'});
  });

  test('rejects non-HTTPS origins', () {
    expect(
      () => CrisisResourcesApi(
        baseUri: Uri.parse('http://api.example.nz'),
        transport: FakeTransport(const ApiResponse(200, '{}')),
      ),
      throwsArgumentError,
    );
  });

  test('rejects non-success API responses', () async {
    final api = CrisisResourcesApi(
      baseUri: Uri.parse('https://api.example.nz'),
      transport: FakeTransport(const ApiResponse(503, '{"detail":"unavailable"}')),
    );
    expect(api.load(null), throwsA(isA<CrisisResourcesApiException>()));
  });
}
