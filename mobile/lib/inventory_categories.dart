part of 'inventory_data.dart';

extension InventoryCategories on InventoryData {
  Future<void> addCategory({
    required String name,
    required String code,
    String description = '',
  }) async {
    final cleanName = name.trim();
    final cleanCode = code.trim();
    final cleanDescription = description.trim();

    if (cleanName.isEmpty || cleanCode.isEmpty) {
      throw Exception('Category name and code are required.');
    }

    if (_categories.any(
      (item) => item.name.toLowerCase() == cleanName.toLowerCase(),
    )) {
      throw Exception('Category name already exists.');
    }

    _categories.add(
      InventoryCategory(
        id: _newLocalId('category', _categories.map((item) => item.id)),
        name: cleanName,
        code: cleanCode,
        description: cleanDescription,
        active: true,
      ),
    );
    notifyListeners();
  }

  Future<void> updateCategory({
    required String categoryId,
    required String name,
    String description = '',
  }) async {
    final index = _categories.indexWhere(
      (item) => item.id == categoryId,
    );

    if (index == -1) {
      throw Exception('Category not found.');
    }

    final cleanName = name.trim();
    final cleanDescription = description.trim();

    if (cleanName.isEmpty) {
      throw Exception('Category name is required.');
    }

    if (_categories.any(
      (item) =>
          item.id != categoryId &&
          item.name.toLowerCase() == cleanName.toLowerCase(),
    )) {
      throw Exception('Category name already exists.');
    }

    final existingCategory = _categories[index];
    _categories[index] = InventoryCategory(
      id: existingCategory.id,
      name: cleanName,
      code: existingCategory.code,
      description: cleanDescription,
      active: existingCategory.active,
    );
    notifyListeners();
  }

  int get activeCategoryCount =>
      _categories.where((item) => item.active).length;

  int getCategoryProductCount(String categoryId) {
    final category = getCategoryById(categoryId);

    if (category == null) return 0;

    return _products
        .where(
          (item) => item.category.toLowerCase() == category.name.toLowerCase(),
        )
        .length;
  }

  Future<void> deleteCategory(String categoryId) async {
    final category = getCategoryById(categoryId);

    if (category == null) {
      throw Exception('Category not found.');
    }

    if (_products.any(
      (item) => item.category.toLowerCase() == category.name.toLowerCase(),
    )) {
      throw Exception('Cannot deactivate a category containing products.');
    }

    await _setCategoryActive(categoryId, false);
  }

  Future<void> toggleCategoryStatus(String categoryId) async {
    final category = getCategoryById(categoryId);

    if (category == null) {
      throw Exception('Category not found.');
    }

    await _setCategoryActive(categoryId, !category.active);
  }

  Future<void> _setCategoryActive(
    String categoryId,
    bool active,
  ) async {
    final index = _categories.indexWhere(
      (item) => item.id == categoryId,
    );

    if (index == -1) {
      throw Exception('Category not found.');
    }

    _categories[index].active = active;
    notifyListeners();
  }
}
