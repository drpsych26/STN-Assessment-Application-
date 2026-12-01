import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:supportive_therapy_network/screens/home_screen.dart';

void main() {
  testWidgets('home screen opens crisis support with offline fallback', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: HomeScreen()));
    await tester.tap(find.text('Crisis and urgent support'));
    await tester.pumpAndSettle();
    expect(find.text('Crisis directory unavailable'), findsOneWidget);
    expect(find.textContaining('call 111 now'), findsOneWidget);
    expect(find.textContaining('1737'), findsOneWidget);
  });
}
