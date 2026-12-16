import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import 'app_settings.dart';
import 'dashboard_screen.dart';
import 'inventory_data.dart';
import 'l10n/app_localizations.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await MobileAds.instance.initialize();
  runApp(const ProviderScope(child: UniversalInventoryApp()));
}

// ============================================================
// MAIN APPLICATION
// ============================================================

class UniversalInventoryApp extends ConsumerWidget {
  const UniversalInventoryApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final settings = ref.watch(appSettingsProvider);
    final inventoryInitialization = ref.watch(inventoryInitializationProvider);

    if (!settings.isLoaded || inventoryInitialization.isLoading) {
      return const MaterialApp(
        debugShowCheckedModeBanner: false,
        home: Scaffold(
          backgroundColor: Color(0xFF080B12),
          body: Center(
            child: CircularProgressIndicator(color: Color(0xFF5798FF)),
          ),
        ),
      );
    }

    if (inventoryInitialization.hasError) {
      return MaterialApp(
        debugShowCheckedModeBanner: false,
        home: Scaffold(
          backgroundColor: const Color(0xFF080B12),
          body: Center(
            child: Padding(
              padding: const EdgeInsets.all(28),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(
                    Icons.storage_rounded,
                    size: 54,
                    color: Color(0xFFFF7676),
                  ),
                  const SizedBox(height: 20),
                  const Text(
                    'Could not load saved inventory data.',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 10),
                  const Text(
                    'Please close and restart the application. '
                    'Your saved data has not been intentionally deleted.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: Color(0xFF9AAAC0), fontSize: 13),
                  ),
                  const SizedBox(height: 24),
                  ElevatedButton.icon(
                    onPressed: () {
                      ref.invalidate(inventoryInitializationProvider);
                    },
                    icon: const Icon(Icons.refresh),
                    label: const Text('TRY AGAIN'),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
    }

    return MaterialApp(
      title: 'Universal Inventory',
      debugShowCheckedModeBanner: false,
      locale: settings.locale,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      themeMode: settings.themeMode,
      theme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.light,
        scaffoldBackgroundColor: const Color(0xFFF4F6FA),
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF4D8DFF),
          brightness: Brightness.light,
        ),
      ),
      darkTheme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF080B12),
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF4D8DFF),
          brightness: Brightness.dark,
        ),
      ),
      home: const SplashScreen(),
    );
  }
}

// ============================================================
// SPLASH SCREEN
// ============================================================

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();

    Timer(const Duration(seconds: 3), () {
      if (!mounted) return;

      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (_) => const DashboardScreen()),
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Stack(
        children: [
          const Positioned(
            top: -150,
            right: -130,
            child: _GlowOrb(size: 340, color: Color(0x334D8DFF)),
          ),
          const Positioned(
            bottom: -180,
            left: -150,
            child: _GlowOrb(size: 360, color: Color(0x221E5B9A)),
          ),
          SafeArea(
            child: LayoutBuilder(
              builder: (context, constraints) {
                return SingleChildScrollView(
                  child: ConstrainedBox(
                    constraints: BoxConstraints(
                      minHeight: constraints.maxHeight,
                    ),
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(28, 24, 28, 30),
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Row(
                            children: [
                              Container(
                                width: 8,
                                height: 8,
                                decoration: const BoxDecoration(
                                  color: Color(0xFF68A5FF),
                                  shape: BoxShape.circle,
                                ),
                              ),
                              const SizedBox(width: 10),
                              const Text(
                                'SMART INVENTORY PLATFORM',
                                style: TextStyle(
                                  color: Color(0xFF9BA9BD),
                                  fontSize: 10,
                                  fontWeight: FontWeight.w600,
                                  letterSpacing: 2.1,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 54),
                          Column(
                            children: [
                              Container(
                                width: 250,
                                height: 250,
                                padding: const EdgeInsets.all(22),
                                decoration: BoxDecoration(
                                  color: const Color(0xFF111824),
                                  borderRadius: BorderRadius.circular(36),
                                  border: Border.all(
                                    color: const Color(0xFF9ABEFF)
                                        .withOpacity(0.18),
                                  ),
                                  boxShadow: [
                                    BoxShadow(
                                      color: const Color(0xFF397DDB)
                                          .withOpacity(0.13),
                                      blurRadius: 45,
                                      spreadRadius: 2,
                                    ),
                                  ],
                                ),
                                child: Image.asset(
                                  'file_000000002550820b98dbddbb87b2bb92.png',
                                  fit: BoxFit.contain,
                                ),
                              ),
                              const SizedBox(height: 38),
                              const Text(
                                'UNIVERSAL',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: Color(0xFFF5F7FB),
                                  fontSize: 31,
                                  fontWeight: FontWeight.w800,
                                  letterSpacing: 4.2,
                                ),
                              ),
                              const SizedBox(height: 4),
                              const Text(
                                'INVENTORY',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: Color(0xFF79AFFF),
                                  fontSize: 22,
                                  fontWeight: FontWeight.w600,
                                  letterSpacing: 7,
                                ),
                              ),
                              const SizedBox(height: 20),
                              Container(
                                width: 46,
                                height: 2,
                                color: const Color(0xFF5798FF),
                              ),
                              const SizedBox(height: 20),
                              const Text(
                                'Everything in its place.',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: Color(0xFFB3BECE),
                                  fontSize: 15,
                                  letterSpacing: 0.6,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 54),
                          Column(
                            children: [
                              const Text(
                                'STOCK  •  OPERATIONS  •  CONTROL',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: Color(0xFF718096),
                                  fontSize: 9,
                                  fontWeight: FontWeight.w600,
                                  letterSpacing: 2,
                                ),
                              ),
                              const SizedBox(height: 12),
                              Text(
                                'A clearer view of your business.',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color:
                                      const Color(0xFF718096).withOpacity(0.8),
                                  fontSize: 11,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

// ============================================================
// BACKGROUND GLOW
// ============================================================

class _GlowOrb extends StatelessWidget {
  const _GlowOrb({required this.size, required this.color});

  final double size;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          gradient: RadialGradient(colors: [color, Colors.transparent]),
        ),
      ),
    );
  }
}
