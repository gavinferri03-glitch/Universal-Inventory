part of 'inventory_data.dart';

extension InventoryProducts on InventoryData {
  String? _categoryIdByName(String categoryName) {
    final name = categoryName.trim().toLowerCase();

    if (name.isEmpty) return null;

    for (final category in _categories) {
      if (category.active && category.name.trim().toLowerCase() == name) {
        return category.id;
      }
    }

    return null;
  }

  InventoryProduct _productFromApiResponse(
    dynamic response, {
    required int quantity,
    required Map<String, int> branchQuantities,
    required int minimumStock,
    String fallbackCategory = '',
    String fallbackSupplier = '',
    String fallbackSupplierId = '',
  }) {
    if (response is! Map) {
      throw const FormatException(
        'The server returned an invalid product record.',
      );
    }

    final item = Map<String, dynamic>.from(response);
    final id = item['id']?.toString() ?? '';
    final name = item['name']?.toString() ?? '';
    final code = item['code']?.toString() ?? '';

    if (id.isEmpty || name.isEmpty || code.isEmpty) {
      throw const FormatException(
        'The server returned a product without an ID, name, or code.',
      );
    }

    final categoryId = item['category_id']?.toString() ?? '';
    var resolvedCategory = fallbackCategory;

    for (final category in _categories) {
      if (category.id == categoryId) {
        resolvedCategory = category.name;
        break;
      }
    }

    final supplierId = item['supplier_id']?.toString() ?? fallbackSupplierId;
    final supplierRecord = supplierId.isEmpty
        ? null
        : InventorySupplierData.instance.getSupplierById(supplierId);

    double readPrice(String field) {
      final value = item[field];
      final parsed = value is num
          ? value.toDouble()
          : double.tryParse(value?.toString() ?? '');

      if (parsed == null || !parsed.isFinite || parsed < 0) {
        throw FormatException('The server returned an invalid product $field.');
      }

      return parsed;
    }

    return InventoryProduct(
      id: id,
      name: name,
      sku: code,
      category: resolvedCategory,
      barcode: item['barcode']?.toString() ?? '',
      description: item['description']?.toString() ?? '',
      costPrice: readPrice('purchase_price'),
      sellingPrice: readPrice('selling_price'),
      unit: item['unit']?.toString() ?? 'pcs',
      minimumStock: minimumStock,
      supplier: supplierRecord?.name ?? fallbackSupplier,
      supplierId: supplierId,
      quantity: quantity,
      branchQuantities: Map<String, int>.from(branchQuantities),
    );
  }

  int _readWholeQuantity(dynamic value, String fieldName) {
    final parsed = value is num
        ? value.toDouble()
        : double.tryParse(value?.toString() ?? '');

    if (parsed == null ||
        !parsed.isFinite ||
        parsed < 0 ||
        parsed.roundToDouble() != parsed) {
      throw FormatException(
        'The mobile app only supports whole-number $fieldName values.',
      );
    }

    return parsed.toInt();
  }

  Future<void> syncProductsFromBackend() async {
    final responses = await Future.wait<dynamic>([
      inventoryApi.getJson('/products/'),
      inventoryApi.getJson('/stock/'),
    ]);

    final productResponse = responses[0];
    final stockResponse = responses[1];

    if (productResponse is! List || stockResponse is! List) {
      throw const FormatException(
        'The server returned invalid product or stock data.',
      );
    }

    final quantitiesByProduct = <String, Map<String, int>>{};
    final reorderLevelsByProduct = <String, int>{};

    for (final value in stockResponse) {
      if (value is! Map) {
        throw const FormatException(
          'The server returned an invalid stock record.',
        );
      }

      final stock = Map<String, dynamic>.from(value);
      final productId = stock['product_id']?.toString() ?? '';
      final branchId = stock['branch_id']?.toString() ?? '';

      if (productId.isEmpty || branchId.isEmpty) {
        throw const FormatException(
          'The server returned stock without a product or branch ID.',
        );
      }

      final quantity = _readWholeQuantity(stock['quantity'], 'stock quantity');
      final reorderLevel = _readWholeQuantity(
        stock['reorder_level'],
        'reorder level',
      );

      quantitiesByProduct.putIfAbsent(
        productId,
        () => <String, int>{},
      )[branchId] = quantity;

      final currentMinimum = reorderLevelsByProduct[productId] ?? 0;
      if (reorderLevel > currentMinimum) {
        reorderLevelsByProduct[productId] = reorderLevel;
      }
    }

    final remoteProducts = <InventoryProduct>[];

    for (final value in productResponse) {
      if (value is! Map) {
        throw const FormatException(
          'The server returned an invalid product record.',
        );
      }

      final item = Map<String, dynamic>.from(value);
      if (item['is_active'] != true) continue;

      final productId = item['id']?.toString() ?? '';
      if (productId.isEmpty) {
        throw const FormatException(
          'The server returned a product without an ID.',
        );
      }

      final branchQuantities =
          quantitiesByProduct[productId] ?? <String, int>{};
      final quantity = branchQuantities.values.fold<int>(
        0,
        (total, branchQuantity) => total + branchQuantity,
      );

      remoteProducts.add(
        _productFromApiResponse(
          item,
          quantity: quantity,
          branchQuantities: branchQuantities,
          minimumStock: reorderLevelsByProduct[productId] ?? 5,
        ),
      );
    }

    _products
      ..clear()
      ..addAll(remoteProducts);

    notifyListeners();
  }

  Future<void> addProduct({
    required String name,
    required String sku,
    required String category,
    String barcode = '',
    String description = '',
    double costPrice = 0,
    required double sellingPrice,
    String unit = 'Pieces',
    required int openingQuantity,
    int minimumStock = 5,
    String supplier = '',
    String supplierId = '',
    String? productId,
    required String initialBranchId,
  }) async {
    final cleanName = name.trim();
    final cleanSku = sku.trim();
    final cleanBarcode = barcode.trim();
    final cleanCategory = category.trim();
    final cleanSupplierId = supplierId.trim();
    final cleanUnit = unit.trim();

    if (cleanName.isEmpty || cleanSku.isEmpty) {
      throw Exception('Product name and SKU are required.');
    }

    if (_products.any(
      (item) => item.sku.toLowerCase() == cleanSku.toLowerCase(),
    )) {
      throw Exception('This SKU already exists.');
    }

    if (cleanBarcode.isNotEmpty &&
        _products.any((item) => item.barcode == cleanBarcode)) {
      throw Exception('This barcode already exists.');
    }

    if (sellingPrice < 0 ||
        costPrice < 0 ||
        openingQuantity < 0 ||
        minimumStock < 0) {
      throw Exception('Prices and quantities cannot be negative.');
    }

    final branch = getBranchById(initialBranchId);
    if (branch == null || !branch.active) {
      throw Exception('Please select an active branch.');
    }

    final categoryId = _categoryIdByName(cleanCategory);
    if (cleanCategory.isNotEmpty && categoryId == null) {
      throw Exception('Please select a category from this business.');
    }

    if (cleanSupplierId.isNotEmpty) {
      final selectedSupplier = InventorySupplierData.instance.getSupplierById(
        cleanSupplierId,
      );
      if (selectedSupplier == null || !selectedSupplier.active) {
        throw Exception('Please select an active supplier.');
      }
    }

    if (cleanUnit.isEmpty) {
      throw Exception('Please select a unit of measurement.');
    }

    final response = await inventoryApi.postJson('/products/', {
      'name': cleanName,
      'code': cleanSku,
      'category_id': categoryId,
      'supplier_id': cleanSupplierId.isEmpty ? null : cleanSupplierId,
      'barcode': cleanBarcode.isEmpty ? null : cleanBarcode,
      'description': description.trim().isEmpty ? null : description.trim(),
      'unit': cleanUnit,
      'purchase_price': costPrice,
      'selling_price': sellingPrice,
      'branch_id': initialBranchId,
      'opening_quantity': openingQuantity,
      'reorder_level': minimumStock,
    });

    final product = _productFromApiResponse(
      response,
      quantity: openingQuantity,
      branchQuantities: {initialBranchId: openingQuantity},
      minimumStock: minimumStock,
      fallbackCategory: cleanCategory,
      fallbackSupplier: supplier.trim(),
      fallbackSupplierId: cleanSupplierId,
    );

    _products.add(product);

    if (openingQuantity > 0) {
      _recordMovement(
        product: product,
        type: 'Stock In',
        quantity: openingQuantity,
        branchId: initialBranchId,
      );
    }

    notifyListeners();
  }

  Future<void> updateProduct({
    required String productId,
    required String name,
    required String category,
    required double costPrice,
    required double sellingPrice,
    required String barcode,
    required String description,
    required String unit,
    required int minimumStock,
    required String supplier,
    String? supplierId,
  }) async {
    final index = _products.indexWhere((item) => item.id == productId);

    if (index == -1) {
      throw Exception('Product not found.');
    }

    final oldProduct = _products[index];
    final cleanName = name.trim();
    final cleanBarcode = barcode.trim();
    final cleanCategory = category.trim();
    final cleanUnit = unit.trim();

    if (cleanName.isEmpty) {
      throw Exception('Product name is required.');
    }

    if (costPrice < 0 || sellingPrice < 0 || minimumStock < 0) {
      throw Exception('Prices and minimum stock cannot be negative.');
    }

    if (cleanBarcode.isNotEmpty &&
        _products.any(
          (item) => item.id != productId && item.barcode == cleanBarcode,
        )) {
      throw Exception('This barcode is already in use.');
    }

    final categoryId = _categoryIdByName(cleanCategory);
    if (cleanCategory.isNotEmpty && categoryId == null) {
      throw Exception('Please select a category from this business.');
    }

    final cleanSupplierId = supplierId == null
        ? oldProduct.supplierId
        : supplierId.trim();

    if (cleanSupplierId.isNotEmpty) {
      final selectedSupplier = InventorySupplierData.instance.getSupplierById(
        cleanSupplierId,
      );
      if (selectedSupplier == null || !selectedSupplier.active) {
        throw Exception('Please select an active supplier.');
      }
    }

    if (cleanUnit.isEmpty) {
      throw Exception('Please select a unit of measurement.');
    }

    final response = await inventoryApi.patchJson('/products/$productId', {
      'name': cleanName,
      'category_id': categoryId,
      'supplier_id': cleanSupplierId.isEmpty ? null : cleanSupplierId,
      'barcode': cleanBarcode.isEmpty ? null : cleanBarcode,
      'description': description.trim().isEmpty ? null : description.trim(),
      'unit': cleanUnit,
      'purchase_price': costPrice,
      'selling_price': sellingPrice,
      'reorder_level': minimumStock,
    });

    _products[index] = _productFromApiResponse(
      response,
      quantity: oldProduct.quantity,
      branchQuantities: oldProduct.branchQuantities,
      minimumStock: minimumStock,
      fallbackCategory: cleanCategory,
      fallbackSupplier: supplier.trim(),
      fallbackSupplierId: cleanSupplierId,
    );

    notifyListeners();
  }

  Future<void> deleteProduct(String productId) async {
    final product = getProductById(productId);

    if (product == null) {
      throw Exception('Product not found.');
    }

    await inventoryApi.patchJson('/products/$productId', {'is_active': false});

    _products.removeWhere((item) => item.id == productId);
    notifyListeners();
  }
}
