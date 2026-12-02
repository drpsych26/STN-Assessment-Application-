import "package:flutter/material.dart";
import "package:hive_flutter/hive_flutter.dart";

import "screens/home_screen.dart";
import "storage/secure_hive.dart";

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  Object? startupError;
  try {
    await Hive.initFlutter();
    await SecureHive.initEncryptedBoxes();
  } catch (error) {
    startupError = error;
  }

  runApp(STNApp(startupError: startupError));
}

// Visual tokens match the current public STN website stylesheet (assets/css/site.css).
// Keep the original logo artwork untouched; colour tokens apply to UI only.
ThemeData _stnTheme() {
  const purple = Color(0xFFAF2CFF);
  const canvas = Color(0xFF08070A);
  const panel = Color(0xFF14121B);
  const panelRaised = Color(0xFF1B1723);
  const ink = Color(0xFFF7F4FA);
  const inkDim = Color(0xFFC8BFD0);
  const inkFaint = Color(0xFF9A91A3);
  const line = Color(0xFF332A3C);

  final scheme = ColorScheme.fromSeed(
    seedColor: purple,
    brightness: Brightness.dark,
  ).copyWith(
    primary: purple,
    onPrimary: const Color(0xFF0A0510),
    secondary: const Color(0xFFD39CFF),
    surface: panel,
    onSurface: ink,
    error: const Color(0xFFFF4D5E),
    onError: Colors.white,
  );

  final base = ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    brightness: Brightness.dark,
    fontFamily: "Manrope",
    scaffoldBackgroundColor: canvas,
    visualDensity: VisualDensity.standard,
  );

  return base.copyWith(
    textTheme: base.textTheme.copyWith(
      displayLarge: const TextStyle(
        fontFamily: "SourceSerif4",
        fontSize: 32,
        height: 1.18,
        fontWeight: FontWeight.w600,
        color: ink,
      ),
      headlineLarge: const TextStyle(
        fontFamily: "SourceSerif4",
        fontSize: 30,
        height: 1.2,
        fontWeight: FontWeight.w600,
        color: ink,
      ),
      headlineMedium: const TextStyle(
        fontFamily: "SourceSerif4",
        fontSize: 26,
        height: 1.22,
        fontWeight: FontWeight.w600,
        color: ink,
      ),
      titleLarge: const TextStyle(
        fontFamily: "SourceSerif4",
        fontSize: 23,
        height: 1.25,
        fontWeight: FontWeight.w600,
        color: ink,
      ),
      titleMedium: const TextStyle(
        fontFamily: "Manrope",
        fontSize: 16,
        height: 1.35,
        fontWeight: FontWeight.w700,
        color: ink,
      ),
      bodyLarge: const TextStyle(
        fontFamily: "Manrope",
        fontSize: 15,
        height: 1.5,
        color: ink,
      ),
      bodyMedium: const TextStyle(
        fontFamily: "Manrope",
        fontSize: 14,
        height: 1.5,
        color: inkDim,
      ),
      bodySmall: const TextStyle(
        fontFamily: "Manrope",
        fontSize: 12,
        height: 1.45,
        color: inkFaint,
      ),
      labelLarge: const TextStyle(
        fontFamily: "Manrope",
        fontSize: 14,
        fontWeight: FontWeight.w700,
      ),
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: canvas,
      foregroundColor: ink,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      centerTitle: false,
      titleTextStyle: TextStyle(
        fontFamily: "SourceSerif4",
        fontWeight: FontWeight.w600,
        fontSize: 20,
        color: ink,
      ),
    ),
    cardTheme: CardThemeData(
      color: panel,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      margin: const EdgeInsets.only(bottom: 12),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: const BorderSide(color: line),
      ),
    ),
    dividerTheme: const DividerThemeData(
      color: line,
      thickness: 1,
      space: 1,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: panelRaised,
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
      hintStyle: const TextStyle(color: inkFaint, fontSize: 14),
      labelStyle: const TextStyle(color: inkDim, fontSize: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: line),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: line),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: purple, width: 1.5),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: Color(0xFFFF4D5E)),
      ),
    ),
    listTileTheme: const ListTileThemeData(
      iconColor: inkDim,
      textColor: ink,
      contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      minVerticalPadding: 10,
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: purple,
        foregroundColor: const Color(0xFF0A0510),
        minimumSize: const Size(48, 48),
        padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 13),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        textStyle: const TextStyle(
          fontFamily: "Manrope",
          fontSize: 14,
          fontWeight: FontWeight.w700,
        ),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: inkDim,
        minimumSize: const Size(48, 48),
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
        side: const BorderSide(color: line),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        textStyle: const TextStyle(
          fontFamily: "Manrope",
          fontSize: 14,
          fontWeight: FontWeight.w700,
        ),
      ),
    ),
    iconTheme: const IconThemeData(color: inkDim),
    splashColor: purple.withValues(alpha: 0.10),
    highlightColor: purple.withValues(alpha: 0.06),
  );
}

class STNApp extends StatelessWidget {
  final Object? startupError;

  const STNApp({super.key, this.startupError});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: "Supportive Therapy Network",
      debugShowCheckedModeBanner: false,
      theme: _stnTheme(),
      home: startupError == null
          ? const HomeScreen()
          : StartupFailureScreen(error: startupError!),
    );
  }
}

class StartupFailureScreen extends StatelessWidget {
  final Object error;

  const StartupFailureScreen({super.key, required this.error});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("STN cannot start safely")),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 640),
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(Icons.error_outline, size: 40, color: Color(0xFFFF4D5E)),
                const SizedBox(height: 16),
                Text(
                  "Secure local storage could not be initialised.",
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 8),
                const Text(
                  "The assessment has been disabled to prevent unsaved or "
                  "unprotected records. Do not enter client information. "
                  "Close the app and contact the system administrator.",
                ),
                const SizedBox(height: 12),
                SelectableText(error.toString()),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
