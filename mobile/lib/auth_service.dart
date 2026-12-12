import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;


class AuthSession {
  const AuthSession({
    required this.accessToken,
    required this.userId,
    required this.organizationId,
  });

  final String accessToken;
  final String userId;
  final String organizationId;

  factory AuthSession.fromJson(Map<String, dynamic> json) {
    return AuthSession(
      accessToken: json['access_token'] as String,
      userId: json['user_id'] as String,
      organizationId: json['organization_id'] as String,
    );
  }
}


class AuthException implements Exception {
  const AuthException(this.message);

  final String message;

  @override
  String toString() => message;
}


class AuthService {
  static const String baseUrl = 'http://10.0.2.2:8000';

  String? _accessToken;
  String? _userId;
  String? _organizationId;

  String? get accessToken => _accessToken;
  String? get userId => _userId;
  String? get organizationId => _organizationId;
  bool get isSignedIn => _accessToken != null;

  Future<AuthSession> login({
    required String email,
    required String password,
  }) async {
    late final http.Response response;

    try {
      response = await http
          .post(
            Uri.parse('$baseUrl/auth/login'),
            headers: const {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
            body: jsonEncode({
              'email': email.trim(),
              'password': password,
            }),
          )
          .timeout(const Duration(seconds: 15));
    } on TimeoutException {
      throw const AuthException(
        'The server took too long to respond. Please try again.',
      );
    } on http.ClientException {
      throw const AuthException(
        'Could not reach the server. Check that the backend is running.',
      );
    }

    Map<String, dynamic> payload = {};
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map<String, dynamic>) {
        payload = decoded;
      }
    } on FormatException {
      throw const AuthException('The server returned an invalid response.');
    }

    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail = payload['detail'];
      throw AuthException(
        detail is String ? detail : 'Sign-in failed. Please try again.',
      );
    }

    final session = AuthSession.fromJson(payload);
    _accessToken = session.accessToken;
    _userId = session.userId;
    _organizationId = session.organizationId;

    return session;
  }

  void signOut() {
    _accessToken = null;
    _userId = null;
    _organizationId = null;
  }
}


final AuthService authService = AuthService();