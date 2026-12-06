import "package:flutter/material.dart";

import "../../models/core_intake.dart";
import "../../widgets/stn_page_frame.dart";
import "clinician_services.dart";

/// Synthetic-only end-to-end intake for non-production API integration testing.
/// It deliberately collects no names, dates of birth, NHI numbers or contact data.
class SyntheticInitialIntakeScreen extends StatefulWidget {
  const SyntheticInitialIntakeScreen({super.key, required this.services});

  final ClinicianServices services;

  @override
  State<SyntheticInitialIntakeScreen> createState() =>
      _SyntheticInitialIntakeScreenState();
}

class _SyntheticInitialIntakeScreenState
    extends State<SyntheticInitialIntakeScreen> {
  final _caseCode = TextEditingController();
  final Map<int, int> _answers = <int, int>{};
  bool _simulationAcknowledged = false;
  bool _busy = false;
  bool _submitted = false;
  String? _clientId;
  String? _assessmentId;
  int _revision = 0;

  @override
  void dispose() {
    _caseCode.dispose();
    super.dispose();
  }

  void _message(String value) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(value), duration: const Duration(seconds: 5)),
    );
  }

  Map<String, Object?> _payload() => <String, Object?>{
        "source_version": "STN-INITIAL-1.0.0",
        "assessment_kind": "whole_person_initial",
        "synthetic_test": true,
        "simulation_acknowledged": true,
        "answers": <String, int>{
          for (final entry in _answers.entries)
            entry.key.toString(): entry.value,
        },
        "unanswered_item_numbers": <int>[
          for (final question in coreIntakeQuestions)
            if (!_answers.containsKey(question.number)) question.number,
        ],
        "unresolved_safety_item_numbers":
            CoreIntakeRules.unresolvedSafetyItems(_answers),
        "limitations":
            "Synthetic integration test only. The source items and 0-4 responses are not a validated diagnostic instrument. No diagnosis, risk classification, crisis disposition, clinician notification or clinical clearance is generated.",
      };

  bool _validate({required bool requireComplete}) {
    final code = _caseCode.text.trim();
    if (!CoreIntakeRules.isSyntheticCaseId(code)) {
      _message("Use a synthetic case ID beginning SYNTH-. Real identifiers are rejected.");
      return false;
    }
    if (!_simulationAcknowledged) {
      _message("Acknowledge the synthetic, non-clinical test boundary first.");
      return false;
    }
    if (!CoreIntakeRules.areAnswersValid(_answers)) {
      _message("One or more responses are invalid.");
      return false;
    }
    if (_answers.isEmpty) {
      _message("Enter at least one response before saving a draft.");
      return false;
    }
    if (requireComplete && !CoreIntakeRules.isComplete(_answers)) {
      _message("Answer all 25 items before submitting the synthetic test for review.");
      return false;
    }
    return true;
  }

  Future<void> _persistDraft() async {
    final payload = _payload();
    if (_clientId == null) {
      // Server-enforced synthetic record (POST /v1/clients/synthetic-uat): the
      // backend sets the synthetic flag itself, refuses later edits, and hides the
      // route in production. The generic client route would store an ordinary record.
      final client = await widget.services.client.createSyntheticUatClientRecord({
        "record_type": "synthetic_uat_client",
        "synthetic_case_id": _caseCode.text.trim(),
        "data_classification": "synthetic",
        "purpose": "private_uat",
      });
      _clientId = "${client["id"]}";
    }
    if (_assessmentId == null) {
      final assessment = await widget.services.client.createAssessment(
        clientId: _clientId!,
        formId: "whole_person_initial",
        formVersion: "v2.6",
        payload: payload,
      );
      _assessmentId = "${assessment["id"]}";
      _revision = (assessment["revision"] as num?)?.toInt() ?? 1;
    } else {
      final updated = await widget.services.client.updateAssessment(
        assessmentId: _assessmentId!,
        revision: _revision,
        payload: payload,
      );
      _revision = (updated["revision"] as num?)?.toInt() ?? (_revision + 1);
    }
  }

  Future<void> _saveDraft() async {
    if (_busy || _submitted || !_validate(requireComplete: false)) return;
    setState(() => _busy = true);
    try {
      await _persistDraft();
      _message("Synthetic draft saved to the authenticated non-production API.");
    } catch (error) {
      _message("Draft was not saved: $error");
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _submit() async {
    if (_busy || _submitted || !_validate(requireComplete: true)) return;
    setState(() => _busy = true);
    try {
      await _persistDraft();
      final safetyFlags = <String>[
        for (final number in CoreIntakeRules.safetyItemNumbers)
          if ((_answers[number] ?? 0) > 0) "core_item_$number",
      ];
      await widget.services.client.submit(_assessmentId!, safetyFlags);
      if (!mounted) return;
      setState(() => _submitted = true);
      _message(
        safetyFlags.isEmpty
            ? "Synthetic intake submitted. No safety-tagged response was positive; this is not a safety clearance."
            : "Synthetic intake submitted with ${safetyFlags.length} clinician-review flag(s). This is not a risk classification or emergency response.",
      );
    } catch (error) {
      _message("Submission did not complete: $error");
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Widget _questionCard(CoreIntakeQuestion question) {
    final selected = _answers[question.number];
    return Card(
      key: ValueKey("api-core-item-${question.number}"),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              "${question.number}. ${question.text}",
              style: Theme.of(context).textTheme.titleMedium,
            ),
            if (question.safetyTagged)
              const Padding(
                padding: EdgeInsets.only(top: 5),
                child: Text(
                  "Designated clinician-review item. A positive response is not a risk assessment.",
                  style: TextStyle(fontSize: 12),
                ),
              ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (var value = 0; value < coreIntakeResponseLabels.length; value++)
                  ChoiceChip(
                    key: ValueKey("api-core-response-${question.number}-$value"),
                    label: Text("$value · ${coreIntakeResponseLabels[value]}"),
                    selected: selected == value,
                    onSelected: (_busy || _submitted)
                        ? null
                        : (chosen) => setState(() {
                              if (chosen) {
                                _answers[question.number] = value;
                              } else {
                                _answers.remove(question.number);
                              }
                            }),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final answered = CoreIntakeRules.answeredCount(_answers);
    return Scaffold(
      appBar: AppBar(title: const Text("New synthetic Whole Person intake")),
      body: StnPageFrame(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const Card(
              child: Padding(
                padding: EdgeInsets.all(16),
                child: Text(
                  "NON-PRODUCTION INTEGRATION TEST — SYNTHETIC DATA ONLY. "
                  "Do not enter a real person's information. This screen is not approved for client care. "
                  "The response scale and source questions are not a validated diagnostic instrument. "
                  "No diagnosis, risk classification, emergency response or automatic clinician notification is generated.",
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
              ),
            ),
            TextField(
              key: const ValueKey("synthetic-case-code"),
              controller: _caseCode,
              enabled: !_busy && !_submitted && _clientId == null,
              textCapitalization: TextCapitalization.characters,
              decoration: const InputDecoration(
                labelText: "Synthetic case ID",
                hintText: "SYNTH-TEST-001",
                helperText: "Only SYNTH- test IDs are accepted.",
              ),
            ),
            CheckboxListTile(
              key: const ValueKey("simulation-acknowledgement"),
              value: _simulationAcknowledged,
              onChanged: (_busy || _submitted)
                  ? null
                  : (value) => setState(
                        () => _simulationAcknowledged = value ?? false,
                      ),
              title: const Text("I understand this is synthetic, non-clinical testing only."),
              controlAffinity: ListTileControlAffinity.leading,
              contentPadding: EdgeInsets.zero,
            ),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Text(
                  "Progress: $answered / ${coreIntakeQuestions.length} answered"
                  "${_assessmentId == null ? "" : "\nAPI assessment: $_assessmentId · revision $_revision"}"
                  "${_submitted ? "\nState: submitted" : ""}",
                ),
              ),
            ),
            for (final question in coreIntakeQuestions) _questionCard(question),
            const SizedBox(height: 12),
            OutlinedButton.icon(
              key: const ValueKey("save-synthetic-api-draft"),
              onPressed: (_busy || _submitted) ? null : _saveDraft,
              icon: const Icon(Icons.save_outlined),
              label: Text(_busy ? "Saving…" : "Save draft to secure API"),
            ),
            const SizedBox(height: 8),
            FilledButton.icon(
              key: const ValueKey("submit-synthetic-api-intake"),
              onPressed: (_busy || _submitted) ? null : _submit,
              icon: const Icon(Icons.send_outlined),
              label: Text(_submitted ? "Submitted" : "Submit synthetic intake for review"),
            ),
            const SizedBox(height: 12),
            const Text(
              "Submitting creates a server-side review item and, for positive designated items, clinician-review flags. It does not contact a roster, page a clinician or provide crisis triage. Immediate danger: call 111.",
            ),
          ],
        ),
      ),
    );
  }
}
