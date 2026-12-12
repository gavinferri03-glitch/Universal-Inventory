import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'auth_service.dart';

class InventoryApiException implements Exception {
  const InventoryApiException(this.message);

  final String message;

  @override
  String toString() => message;
}

class InventoryApi {
  Map<String, String> get _headers {
    final token = authService.accessToken;

    if (token == null || token.isEmpty) {
      throw const InventoryApiException(
        'Please sign in before accessing inventory.',
      );
    }

    return {
      'Accept': 'application/json',
      'Content-Type': 'application/json',
      'Authorization': 'Bearer $token',
    };
  }

  Future<dynamic> getJson(String path) {
    return _request('GET', path);
  }

  Future<dynamic> postJson(
    String path,
    Map<String, dynamic> body,
  ) {
    return _request('POST', path, body: body);
  }

  Future<dynamic> patchJson(
    String path,
    Map<String, dynamic> body,
  ) {
    return _request('PATCH', path, body: body);
  }

  Future<dynamic> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final baseUrl = AuthService.baseUrl;
    final uri = Uri.parse('$baseUrl$path');
    late final http.Response response;

    try {
      switch (method) {
        case 'GET':
          response = await http
              .get(uri, headers: _headers)
              .timeout(const Duration(seconds: 20));
          break;

        case 'POST':
          response = await http
              .post(
                uri,
                headers: _headers,
                body: jsonEncode(body),
              )
              .timeout(const Duration(seconds: 20));
          break;

        case 'PATCH':
          response = await http
              .patch(
                uri,
                headers: _headers,
                body: jsonEncode(body),
              )
              .timeout(const Duration(seconds: 20));
          break;

        default:
          throw const InventoryApiException(
            'Unsupported API request method.',
          );
      }
    } on TimeoutException {
      throw const InventoryApiException(
        'The server took too long to respond.',
      );
    } on http.ClientException {
      throw const InventoryApiException(
        'Could not reach the server. Check that the backend is running.',
      );
    }

    dynamic decodedResponse;

    if (response.body.isNotEmpty) {
      try {
        decodedResponse = jsonDecode(response.body);
      } on FormatException {
        throw const InventoryApiException(
          'The server returned an invalid response.',
        );
      }
    }

    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail = decodedResponse is Map
          ? decodedResponse['detail']
          : null;

      throw InventoryApiException(
        detail is String ? detail : 'The inventory request failed.',
      );
    }

    return decodedResponse;
  }
}

final InventoryApi inventoryApi = InventoryApi();
