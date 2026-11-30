import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:supportive_therapy_network/screens/clinical_formulation_screen.dart';

void main() {
  testWidgets('captures clinician formulation and submits a draft without diagnosis',
      (tester) async {
    Map<String, dynamic>? submitted;
    await tester.pumpWidget(MaterialApp(home: ClinicalFormulationScreen(
      initialAssessment: const {
        "id": "initial-1",
        "form_version": "v2.6",
        "payload": {"presenting_problem": "Synthetic initial context"},
      },
      saveDraft: (payload) async { submitted = payload; },
    )));
    await tester.pumpAndSettle();

    expect(find.text('Clinician-led assessment only'), findsOneWidget);
    expect(find.textContaining('does not generate a diagnosis'), findsOneWidget);
    expect(find.text('Imported initial assessment context'), findsOneWidget);
    expect(find.textContaining('initial-1'), findsOneWidget);
    await tester.enterText(find.byType(TextFormField).first, 'Synthetic presenting concern');
    await tester.scrollUntilVisible(find.text('Integrated 5Ps formulation'), 400);
    await tester.pumpAndSettle();
    final fivePsField = find.ancestor(
      of: find.text('Integrated 5Ps formulation'),
      matching: find.byType(TextFormField),
    );
    expect(fivePsField, findsOneWidget);
    await tester.enterText(fivePsField, 'Synthetic 5Ps summary');
    await tester.tap(find.text('Save draft to secure record'));
    await tester.pumpAndSettle();

    expect(submitted, isNotNull);
    expect(submitted!['assessment_stage'], 'second_stage_clinician_led');
    expect(submitted!['formal_diagnosis_recorded'], isFalse);
    expect(submitted!['workflow_state'], 'draft');
    expect(submitted!['sections']['presenting_problem'], 'Synthetic presenting concern');
    expect(submitted!['sections']['formulation_5ps'], 'Synthetic 5Ps summary');
  });

  testWidgets('diagnostic indication options remain status labels, not diagnoses',
      (tester) async {
    await tester.pumpWidget(MaterialApp(home: ClinicalFormulationScreen(
      saveDraft: (_) async {},
    )));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(DropdownButtonFormField<String>));
    await tester.pumpAndSettle();
    expect(find.text('Possible - requires more information'), findsOneWidget);
    expect(find.text('Refer for specialist assessment'), findsOneWidget);
    expect(find.text('Major depressive disorder'), findsNothing);
  });
}
