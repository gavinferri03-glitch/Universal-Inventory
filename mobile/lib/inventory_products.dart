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
      throw Exception('Please select a category from this device.');
    }

    InventorySupplier? selectedSupplier;
    if (cleanSupplierId.isNotEmpty) {
      selectedSupplier = InventorySupplierData.instance.getSupplierById(
        cleanSupplierId,
      );
      if (selectedSupplier == null || !selectedSupplier.active) {
        throw Exception('Please select an active supplier.');
      }
    }

    if (cleanUnit.isEmpty) {
      throw Exception('Please select a unit of measurement.');
    }

    final requestedId = productId?.trim();
    final id = requestedId == null || requestedId.isEmpty
        ? _newLocalId('product', _products.map((item) => item.id))
        : requestedId;

    if (_products.any((item) => item.id == id)) {
      throw Exception('A product with this ID already exists.');
    }

    final product = InventoryProduct(
      id: id,
      name: cleanName,
      sku: cleanSku,
      category: cleanCategory,
      barcode: cleanBarcode,
      description: description.trim(),
      costPrice: costPrice,
      sellingPrice: sellingPrice,
      unit: cleanUnit,
      minimumStock: minimumStock,
      supplier: selectedSupplier?.name ?? supplier.trim(),
      supplierId: cleanSupplierId,
      quantity: openingQuantity,
      branchQuantities: {initialBranchId: openingQuantity},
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
      throw Exception('Please select a category from this device.');
    }

    final cleanSupplierId =
        supplierId == null ? oldProduct.supplierId : supplierId.trim();

    InventorySupplier? selectedSupplier;
    if (cleanSupplierId.isNotEmpty) {
      selectedSupplier = InventorySupplierData.instance.getSupplierById(
        cleanSupplierId,
      );
      if (selectedSupplier == null || !selectedSupplier.active) {
        throw Exception('Please select an active supplier.');
      }
    }

    if (cleanUnit.isEmpty) {
      throw Exception('Please select a unit of measurement.');
    }

    _products[index] = InventoryProduct(
      id: oldProduct.id,
      name: cleanName,
      sku: oldProduct.sku,
      category: cleanCategory,
      barcode: cleanBarcode,
      description: description.trim(),
      costPrice: costPrice,
      sellingPrice: sellingPrice,
      unit: cleanUnit,
      minimumStock: minimumStock,
      supplier: selectedSupplier?.name ?? supplier.trim(),
      supplierId: cleanSupplierId,
      quantity: oldProduct.quantity,
      branchQuantities: Map<String, int>.from(oldProduct.branchQuantities),
    );

    notifyListeners();
  }

  Future<void> deleteProduct(String productId) async {
    if (getProductById(productId) == null) {
      throw Exception('Product not found.');
    }

    _products.removeWhere((item) => item.id == productId);
    notifyListeners();
  }
}
