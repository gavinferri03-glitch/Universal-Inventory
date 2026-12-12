part of 'inventory_data.dart';

extension InventoryBranches on InventoryData {
  InventoryBranch _branchFromApiResponse(dynamic response) {
    if (response is! Map) {
      throw const FormatException(
        'The server returned an invalid branch record.',
      );
    }

    final item = Map<String, dynamic>.from(response);
    final id = item['id']?.toString() ?? '';
    final name = item['name']?.toString() ?? '';

    if (id.isEmpty || name.isEmpty) {
      throw const FormatException(
        'The server returned a branch without an ID or name.',
      );
    }

    return InventoryBranch(
      id: id,
      name: name,
      code: item['code']?.toString() ?? '',
      city: item['city']?.toString() ?? '',
      address: item['address']?.toString() ?? '',
      phone: item['phone']?.toString() ?? '',
      email: item['email']?.toString() ?? '',
      manager: item['manager_name']?.toString() ?? '',
      active: item['is_active'] is bool
          ? item['is_active'] as bool
          : true,
    );
  }

  Future<void> syncBranchesFromBackend() async {
    final response = await inventoryApi.getJson('/branches/');

    if (response is! List) {
      throw const FormatException(
        'The server returned an invalid branch list.',
      );
    }

    final remoteBranches = <InventoryBranch>[];

    for (final value in response) {
      remoteBranches.add(_branchFromApiResponse(value));
    }

    _branches
      ..clear()
      ..addAll(remoteBranches);

    notifyListeners();
  }

  int get activeBranchCount {
    return _branches.where((branch) => branch.active).length;
  }

  Future<void> addBranch({
    required String name,
    required String code,
    required String city,
    required String address,
    required String phone,
    required String email,
    required String manager,
  }) async {
    final cleanName = name.trim();
    final cleanCode = code.trim();
    final cleanCity = city.trim();

    if (cleanName.isEmpty || cleanCode.isEmpty || cleanCity.isEmpty) {
      throw Exception('Branch name, code, and city are required.');
    }

    if (_branches.any(
      (branch) => branch.code.toLowerCase() == cleanCode.toLowerCase(),
    )) {
      throw Exception('A branch with this code already exists.');
    }

    final response = await inventoryApi.postJson(
      '/branches/',
      {
        'name': cleanName,
        'city': cleanCity,
        'address': address.trim().isEmpty ? null : address.trim(),
        'phone': phone.trim().isEmpty ? null : phone.trim(),
        'email': email.trim().isEmpty ? null : email.trim(),
        'manager_name': manager.trim().isEmpty ? null : manager.trim(),
        'is_main': _branches.isEmpty,
      },
    );

    _branches.add(_branchFromApiResponse(response));
    notifyListeners();
  }

  Future<void> updateBranch({
    required String id,
    required String name,
    required String code,
    required String city,
    required String address,
    required String phone,
    required String email,
    required String manager,
  }) async {
    final index = _branches.indexWhere((branch) => branch.id == id);

    if (index == -1) {
      throw Exception('Branch not found.');
    }

    final cleanName = name.trim();
    final cleanCode = code.trim();
    final cleanCity = city.trim();

    if (cleanName.isEmpty || cleanCode.isEmpty || cleanCity.isEmpty) {
      throw Exception('Branch name, code, and city are required.');
    }

    if (_branches.any(
      (branch) =>
          branch.id != id &&
          branch.code.toLowerCase() == cleanCode.toLowerCase(),
    )) {
      throw Exception('A branch with this code already exists.');
    }

    final response = await inventoryApi.patchJson(
      '/branches/$id',
      {
        'name': cleanName,
        'city': cleanCity,
        'address': address.trim().isEmpty ? null : address.trim(),
        'phone': phone.trim().isEmpty ? null : phone.trim(),
        'email': email.trim().isEmpty ? null : email.trim(),
        'manager_name': manager.trim().isEmpty ? null : manager.trim(),
      },
    );

    _branches[index] = _branchFromApiResponse(response);
    notifyListeners();
  }

  Future<void> deleteBranch(String branchId) async {
    final index = _branches.indexWhere(
      (branch) => branch.id == branchId,
    );

    if (index == -1) return;

    final branch = _branches[index];

    if (activeBranchCount <= 1 && branch.active) {
      throw Exception('At least one active branch must remain.');
    }

    await _setBranchActive(branchId, false);
  }

  Future<void> toggleBranchStatus(String branchId) async {
    final index = _branches.indexWhere(
      (branch) => branch.id == branchId,
    );

    if (index == -1) {
      throw Exception('Branch not found.');
    }

    final branch = _branches[index];

    if (branch.active && activeBranchCount <= 1) {
      throw Exception('At least one active branch must remain.');
    }

    await _setBranchActive(branchId, !branch.active);
  }

  Future<void> _setBranchActive(
    String branchId,
    bool active,
  ) async {
    final index = _branches.indexWhere(
      (branch) => branch.id == branchId,
    );

    if (index == -1) {
      throw Exception('Branch not found.');
    }

    final response = await inventoryApi.patchJson(
      '/branches/$branchId',
      {'is_active': active},
    );

    _branches[index] = _branchFromApiResponse(response);
    notifyListeners();
  }
}

