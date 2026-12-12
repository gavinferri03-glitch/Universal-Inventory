part of 'inventory_data.dart';

extension InventoryCategories on InventoryData {
  InventoryCategory _categoryFromApiResponse(dynamic response) {
    if (response is! Map) {
      throw const FormatException(
        'The server returned an invalid category record.',
      );
    }

    final item = Map<String, dynamic>.from(response);
    final id = item['id']?.toString() ?? '';
    final name = item['name']?.toString() ?? '';

    if (id.isEmpty || name.isEmpty) {
      throw const FormatException(
        'The server returned a category without an ID or name.',
      );
    }

    return InventoryCategory(
      id: id,
      name: name,
      code: item['code']?.toString() ?? '',
      description: item['description']?.toString() ?? '',
      active: item['is_active'] is bool
          ? item['is_active'] as bool
          : true,
    );
  }

  Future<void> syncCategoriesFromBackend() async {
    final response = await inventoryApi.getJson('/categories/');

    if (response is! List) {
      throw const FormatException(
        'The server returned an invalid category list.',
      );
    }

    final remoteCategories = <InventoryCategory>[];

    for (final value in response) {
      remoteCategories.add(_categoryFromApiResponse(value));
    }

    _categories
      ..clear()
      ..addAll(remoteCategories);

    notifyListeners();
  }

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

    final response = await inventoryApi.postJson(
      '/categories/',
      {
        'name': cleanName,
        'description':
            cleanDescription.isEmpty ? null : cleanDescription,
      },
    );

    _categories.add(_categoryFromApiResponse(response));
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

    final response = await inventoryApi.patchJson(
      '/categories/$categoryId',
      {
        'name': cleanName,
        'description':
            cleanDescription.isEmpty ? null : cleanDescription,
      },
    );

    _categories[index] = _categoryFromApiResponse(response);
    notifyListeners();
  }

  int get activeCategoryCount =>
      _categories.where((item) => item.active).length;

  int getCategoryProductCount(String categoryId) {
    final category = getCategoryById(categoryId);

    if (category == null) return 0;

    return _products
        .where(
          (item) =>
              item.category.toLowerCase() ==
              category.name.toLowerCase(),
        )
        .length;
  }

  Future<void> deleteCategory(String categoryId) async {
    final category = getCategoryById(categoryId);

    if (category == null) {
      throw Exception('Category not found.');
    }

    if (_products.any(
      (item) =>
          item.category.toLowerCase() ==
          category.name.toLowerCase(),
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

    final response = await inventoryApi.patchJson(
      '/categories/$categoryId',
      {'is_active': active},
    );

    _categories[index] = _categoryFromApiResponse(response);
    notifyListeners();
  }
}
