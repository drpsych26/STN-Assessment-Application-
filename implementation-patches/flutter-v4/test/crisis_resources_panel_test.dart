import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:supportive_therapy_network_v4/screens/crisis_resources_panel.dart';

void main() {
  testWidgets('shows provisional status and emergency contact', (tester) async {
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: CrisisResourcesPanel(
      loadResources: (_) async => {
        'approval': {'status': 'provisional', 'clinically_approved': false,
          'notice': 'Human verification is required.'},
        'stn_statement': 'STN is not an emergency service. Messages are not monitored.',
        'tiers': [{'heading': 'Immediate danger', 'when': 'Call for immediate help.',
          'actions': [{'label': 'Call 111', 'phone': '111', 'tel': '111',
            'hours': '24/7', 'detail': 'Police, fire and ambulance.'}]}],
        'regions': [],
      },
    ))));
    await tester.pumpAndSettle();
    expect(find.text('Provisional crisis information'), findsOneWidget);
    expect(find.text('Human verification is required.'), findsOneWidget);
    expect(find.text('Immediate danger'), findsOneWidget);
    expect(find.text('111'), findsOneWidget);
  });

  testWidgets('shows safe emergency fallback if directory cannot load', (tester) async {
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: CrisisResourcesPanel(
      loadResources: (_) async => throw Exception('offline'),
    ))));
    await tester.pumpAndSettle();
    expect(find.text('Crisis directory unavailable'), findsOneWidget);
    expect(find.textContaining('call 111 now'), findsOneWidget);
    expect(find.textContaining('1737'), findsOneWidget);
  });

  testWidgets('loads region-specific information after selection', (tester) async {
    String? requested;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: CrisisResourcesPanel(
      loadResources: (region) async {
        requested = region;
        return {
          'approval': {'status': 'provisional', 'clinically_approved': false},
          'tiers': [],
          'regions': [{'id': 'auckland', 'name': 'Auckland',
            'status': 'see_source', 'teams': []}],
          'see_source_text': 'Check official directory or call 111.',
        };
      },
    ))));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(DropdownButtonFormField<String>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Auckland').last);
    await tester.pumpAndSettle();
    expect(requested, 'auckland');
    expect(find.textContaining('not independently verified'), findsOneWidget);
  });
}
