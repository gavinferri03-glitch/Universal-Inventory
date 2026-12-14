part of 'inventory_data.dart';

extension InventoryBranches on InventoryData {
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

    _branches.add(
      InventoryBranch(
        id: _newLocalId('branch', _branches.map((branch) => branch.id)),
        name: cleanName,
        code: cleanCode,
        city: cleanCity,
        address: address.trim(),
        phone: phone.trim(),
        email: email.trim(),
        manager: manager.trim(),
        active: true,
      ),
    );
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

    final existingBranch = _branches[index];
    _branches[index] = InventoryBranch(
      id: existingBranch.id,
      name: cleanName,
      code: cleanCode,
      city: cleanCity,
      address: address.trim(),
      phone: phone.trim(),
      email: email.trim(),
      manager: manager.trim(),
      active: existingBranch.active,
    );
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

    _branches[index].active = active;
    notifyListeners();
  }
}
