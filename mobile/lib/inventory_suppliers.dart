import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'inventory_api.dart';


class InventorySupplier {
  final String id;
  final String code;
  final String name;
  final String contactPerson;
  final String phone;
  final String email;
  final String address;
  final String panVat;
  final String paymentTerms;
  final DateTime createdAt;
  bool active;

  InventorySupplier({
    required this.id,
    required this.code,
    required this.name,
    this.contactPerson = '',
    this.phone = '',
    this.email = '',
    this.address = '',
    this.panVat = '',
    this.paymentTerms = 'Cash',
    required this.createdAt,
    this.active = true,
  });

  Map<String, dynamic> toMap() => {
        'id': id,
        'code': code,
        'name': name,
        'contactPerson': contactPerson,
        'phone': phone,
        'email': email,
        'address': address,
        'panVat': panVat,
        'paymentTerms': paymentTerms,
        'createdAt': createdAt.toIso8601String(),
        'active': active,
      };

  factory InventorySupplier.fromMap(Map<String, dynamic> map) {
    return InventorySupplier(
      id: map['id']?.toString() ?? '',
      code: map['code']?.toString() ?? '',
      name: map['name']?.toString() ?? '',
      contactPerson: map['contactPerson']?.toString() ?? '',
      phone: map['phone']?.toString() ?? '',
      email: map['email']?.toString() ?? '',
      address: map['address']?.toString() ?? '',
      panVat: map['panVat']?.toString() ?? '',
      paymentTerms: map['paymentTerms']?.toString() ?? 'Cash',
      createdAt: DateTime.tryParse(
            map['createdAt']?.toString() ?? '',
          ) ??
          DateTime.now(),
      active: map['active'] is bool ? map['active'] as bool : true,
    );
  }
}


class InventorySupplierData extends ChangeNotifier {
  InventorySupplierData._();

  static final InventorySupplierData instance =
      InventorySupplierData._();

  static const String _storageKey =
      'universal_inventory_suppliers_v1';
  static const String _backupStorageKey =
      'universal_inventory_suppliers_before_backend_v1';
  static const String _backupCompletedKey =
      'universal_inventory_suppliers_backup_completed_v1';

  final List<InventorySupplier> _suppliers = [];

  bool _initialized = false;
  Future<void> _saveQueue = Future<void>.value();

  List<InventorySupplier> get suppliers =>
      List.unmodifiable(_suppliers);

  List<InventorySupplier> get activeSuppliers =>
      List.unmodifiable(_suppliers.where((supplier) => supplier.active));

  int get totalSuppliers => _suppliers.length;

  int get activeSupplierCount =>
      _suppliers.where((supplier) => supplier.active).length;

  int get inactiveSupplierCount =>
      _suppliers.where((supplier) => !supplier.active).length;

  Future<void> initialize() async {
    if (_initialized) return;

    final preferences = await SharedPreferences.getInstance();
    final saved = preferences.getString(_storageKey);

    if (saved != null && saved.isNotEmpty) {
      final decoded = jsonDecode(saved);

      if (decoded is List) {
        _suppliers
          ..clear()
          ..addAll(
            decoded.whereType<Map>().map(
              (item) => InventorySupplier.fromMap(
                Map<String, dynamic>.from(item),
              ),
            ),
          );
      }
    }

    _initialized = true;
    notifyListeners();
  }

  Future<void> _backupLocalSuppliersOnce() async {
    final preferences = await SharedPreferences.getInstance();

    if (preferences.getBool(_backupCompletedKey) == true) {
      return;
    }

    final localData = preferences.getString(_storageKey);

    if (localData != null) {
      await preferences.setString(_backupStorageKey, localData);
    }

    await preferences.setBool(_backupCompletedKey, true);
  }

  Future<List<InventorySupplier>> loadLocalBackup() async {
    final preferences = await SharedPreferences.getInstance();
    final saved = preferences.getString(_backupStorageKey);

    if (saved == null || saved.isEmpty) {
      return [];
    }

    final decoded = jsonDecode(saved);

    if (decoded is! List) {
      throw const FormatException(
        'The saved supplier backup has an invalid format.',
      );
    }

    return decoded
        .whereType<Map>()
        .map(
          (item) => InventorySupplier.fromMap(
            Map<String, dynamic>.from(item),
          ),
        )
        .toList();
  }

  InventorySupplier _supplierFromApiResponse(
    dynamic response, {
    required String fallbackPaymentTerms,
  }) {
    if (response is! Map) {
      throw const FormatException(
        'The server returned an invalid supplier record.',
      );
    }

    final item = Map<String, dynamic>.from(response);
    final id = item['id']?.toString() ?? '';
    final name = item['name']?.toString() ?? '';

    if (id.isEmpty || name.isEmpty) {
      throw const FormatException(
        'The server returned a supplier without an ID or name.',
      );
    }

    return InventorySupplier(
      id: id,
      code: item['code']?.toString() ?? '',
      name: name,
      contactPerson: item['contact_person']?.toString() ?? '',
      phone: item['phone']?.toString() ?? '',
      email: item['email']?.toString() ?? '',
      address: item['address']?.toString() ?? '',
      panVat: item['tax_number']?.toString() ?? '',
      paymentTerms:
          item['payment_terms']?.toString() ?? fallbackPaymentTerms,
      createdAt: DateTime.tryParse(
            item['created_at']?.toString() ?? '',
          ) ??
          DateTime.now(),
      active: item['is_active'] is bool
          ? item['is_active'] as bool
          : true,
    );
  }
  Future<void> syncFromBackend() async {
    await initialize();
    await _backupLocalSuppliersOnce();

    final response = await inventoryApi.getJson('/suppliers/');

    if (response is! List) {
      throw const FormatException(
        'The server returned an invalid supplier list.',
      );
    }

    final previousSuppliers = List<InventorySupplier>.from(_suppliers);
    final remoteSuppliers = <InventorySupplier>[];

    for (final value in response) {
      if (value is! Map) {
        throw const FormatException(
          'The server returned an invalid supplier record.',
        );
      }

      final item = Map<String, dynamic>.from(value);
      final id = item['id']?.toString() ?? '';
      final name = item['name']?.toString().toLowerCase() ?? '';

      InventorySupplier? previous;
      for (final supplier in previousSuppliers) {
        if (supplier.id == id ||
            supplier.name.trim().toLowerCase() == name) {
          previous = supplier;
          break;
        }
      }

      remoteSuppliers.add(
        _supplierFromApiResponse(
          item,
          fallbackPaymentTerms: previous?.paymentTerms ?? 'Cash',
        ),
      );
    }

    _suppliers
      ..clear()
      ..addAll(remoteSuppliers);

    await _save();
    notifyListeners();
  }

  Future<void> _save() {
    final snapshot = jsonEncode(
      _suppliers.map((supplier) => supplier.toMap()).toList(),
    );

    _saveQueue = _saveQueue.then((_) async {
      final preferences = await SharedPreferences.getInstance();
      await preferences.setString(_storageKey, snapshot);
    });

    return _saveQueue;
  }

  String generateSupplierCode() {
    var number = _suppliers.length + 1;
    var code = 'SUP-${number.toString().padLeft(4, '0')}';

    while (_suppliers.any((supplier) => supplier.code == code)) {
      number++;
      code = 'SUP-${number.toString().padLeft(4, '0')}';
    }

    return code;
  }

  InventorySupplier? getSupplierById(String id) {
    for (final supplier in _suppliers) {
      if (supplier.id == id) return supplier;
    }
    return null;
  }

  InventorySupplier? getSupplierByCode(String code) {
    for (final supplier in _suppliers) {
      if (supplier.code.toLowerCase() == code.toLowerCase()) {
        return supplier;
      }
    }
    return null;
  }

  Future<InventorySupplier> addSupplier({
    required String name,
    String code = '',
    String contactPerson = '',
    required String phone,
    String email = '',
    String address = '',
    String panVat = '',
    String paymentTerms = 'Cash',
  }) async {
    final cleanName = name.trim();
    final cleanCode = code.trim();
    final cleanPhone = phone.trim();
    final cleanEmail = email.trim();

    if (cleanName.isEmpty || cleanPhone.isEmpty) {
      throw Exception('Supplier name and phone are required.');
    }

    if (cleanCode.isNotEmpty &&
        _suppliers.any(
          (supplier) =>
              supplier.code.toLowerCase() == cleanCode.toLowerCase(),
        )) {
      throw Exception('This supplier code already exists.');
    }

    final response = await inventoryApi.postJson(
      '/suppliers/',
      {
        'name': cleanName,
        'code': cleanCode.isEmpty ? null : cleanCode,
        'contact_person': contactPerson.trim().isEmpty
            ? null
            : contactPerson.trim(),
        'phone': cleanPhone,
        'email': cleanEmail.isEmpty ? null : cleanEmail,
        'address': address.trim().isEmpty ? null : address.trim(),
        'tax_number': panVat.trim().isEmpty ? null : panVat.trim(),
        'payment_terms': paymentTerms.trim().isEmpty
            ? 'Cash'
            : paymentTerms.trim(),
      },
    );

    final supplier = _supplierFromApiResponse(
      response,
      fallbackPaymentTerms: paymentTerms,
    );

    _suppliers.add(supplier);
    await _save();
    notifyListeners();

    return supplier;
  }

  Future<void> updateSupplier({
    required String supplierId,
    required String name,
    required String code,
    required String phone,
    String contactPerson = '',
    String email = '',
    String address = '',
    String panVat = '',
    String paymentTerms = 'Cash',
  }) async {
    final index = _suppliers.indexWhere(
      (supplier) => supplier.id == supplierId,
    );

    if (index == -1) {
      throw Exception('Supplier not found.');
    }

    final cleanName = name.trim();
    final cleanCode = code.trim();
    final cleanPhone = phone.trim();
    final cleanEmail = email.trim();

    if (cleanName.isEmpty || cleanPhone.isEmpty) {
      throw Exception('Supplier name and phone are required.');
    }

    if (cleanCode.isEmpty) {
      throw Exception('Supplier code is required.');
    }

    if (_suppliers.any(
      (supplier) =>
          supplier.id != supplierId &&
          supplier.code.toLowerCase() == cleanCode.toLowerCase(),
    )) {
      throw Exception('This supplier code already exists.');
    }

    final response = await inventoryApi.patchJson(
      '/suppliers/$supplierId',
      {
        'name': cleanName,
        'code': cleanCode,
        'contact_person': contactPerson.trim().isEmpty
            ? null
            : contactPerson.trim(),
        'phone': cleanPhone,
        'email': cleanEmail.isEmpty ? null : cleanEmail,
        'address': address.trim().isEmpty ? null : address.trim(),
        'tax_number': panVat.trim().isEmpty ? null : panVat.trim(),
        'payment_terms': paymentTerms.trim().isEmpty
            ? 'Cash'
            : paymentTerms.trim(),
      },
    );

    _suppliers[index] = _supplierFromApiResponse(
      response,
      fallbackPaymentTerms: paymentTerms,
    );

    await _save();
    notifyListeners();
  }

  Future<void> setSupplierActive(
    String supplierId,
    bool active,
  ) async {
    final index = _suppliers.indexWhere(
      (supplier) => supplier.id == supplierId,
    );

    if (index == -1) {
      throw Exception('Supplier not found.');
    }

    final response = await inventoryApi.patchJson(
      '/suppliers/$supplierId',
      {'is_active': active},
    );

    _suppliers[index] = _supplierFromApiResponse(
      response,
      fallbackPaymentTerms: _suppliers[index].paymentTerms,
    );

    await _save();
    notifyListeners();
  }

  List<InventorySupplier> searchSuppliers(String query) {
    final value = query.trim().toLowerCase();

    if (value.isEmpty) return suppliers;

    return _suppliers.where((supplier) {
      return supplier.name.toLowerCase().contains(value) ||
          supplier.code.toLowerCase().contains(value) ||
          supplier.phone.toLowerCase().contains(value) ||
          supplier.email.toLowerCase().contains(value) ||
          supplier.contactPerson.toLowerCase().contains(value);
    }).toList();
  }
}


final inventorySupplierProvider =
    ChangeNotifierProvider<InventorySupplierData>((ref) {
  return InventorySupplierData.instance;
});


final supplierInitializationProvider = FutureProvider<void>((ref) async {
  await ref.read(inventorySupplierProvider).initialize();
});
