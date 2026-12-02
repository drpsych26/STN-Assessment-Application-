import 'dart:convert';

import 'package:flutter/material.dart';

import '../widgets/stn_page_frame.dart';

typedef SaveFormulationDraft = Future<void> Function(Map<String, dynamic> payload);

/// Stage-two clinician-led formulation capture. This screen does not score
/// instruments, infer risk, recommend a diagnosis or create a clinical sign-off.
class ClinicalFormulationScreen extends StatefulWidget {
  const ClinicalFormulationScreen({
    super.key,
    required this.saveDraft,
    this.initialAssessment,
  });

  final SaveFormulationDraft saveDraft;
  final Map<String, dynamic>? initialAssessment;

  @override
  State<ClinicalFormulationScreen> createState() => _ClinicalFormulationScreenState();
}

class _ClinicalFormulationScreenState extends State<ClinicalFormulationScreen> {
  final _formKey = GlobalKey<FormState>();
  final _controllers = <String, TextEditingController>{
    for (final key in _fieldLabels.keys) key: TextEditingController(),
  };
  String _indication = 'not_assessed';
  bool _saving = false;
  bool _saved = false;

  static const _indications = <String, String>{
    'not_assessed': 'Not assessed',
    'not_supported': 'Not supported by current evidence',
    'possible': 'Possible - requires more information',
    'supported_for_consideration': 'Supported for clinician consideration',
    'rule_out_under_review': 'Rule-out / alternative explanation under review',
    'specialist_referral': 'Refer for specialist assessment',
  };

  static const _fieldLabels = <String, String>{
    'presenting_problem': 'Presenting problem',
    'chronology': 'Chronology and course',
    'mental_state_examination': 'Mental State Examination (MSE)',
    'measure_evidence': 'Validated measure evidence (name, version, permission and result reference)',
    'domain_evidence': 'Diagnostic-domain evidence (supporting and contradictory evidence)',
    'differential_and_rule_outs': 'Differential diagnosis, rule-outs and uncertainty',
    'formulation_5ps': 'Integrated 5Ps formulation',
    'te_whare_tapa_wha': 'Te Whare Tapa Whā formulation',
    'safety_status_and_actions': 'Safety status and actions (clinician-recorded)',
    'treatment_referral_wraparound_plan': 'Treatment, referral and wrap-around plan',
    'review_interval_and_outcomes': 'Review interval and outcome measures',
  };

  @override
  void dispose() {
    for (final controller in _controllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _save() async {
    if (_saving || _saved || !_formKey.currentState!.validate()) return;
    setState(() => _saving = true);
    final payload = <String, dynamic>{
      'assessment_stage': 'second_stage_clinician_led',
      'diagnostic_indication_status': _indication,
      'formal_diagnosis_recorded': false,
      'sections': {
        for (final entry in _controllers.entries)
          entry.key: entry.value.text.trim(),
      },
      'workflow_state': 'draft',
    };
    try {
      await widget.saveDraft(payload);
      if (!mounted) return;
      setState(() => _saved = true);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Draft sent to the configured clinical record service.')),
      );
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Draft was not saved. Check the secure connection and try again.')),
      );
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Clinical Formulation Assessment')),
        body: StnPageFrame(
          child: Form(
            key: _formKey,
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                _notice(context),
                if (widget.initialAssessment != null) _importedAssessment(context, widget.initialAssessment!),
                const SizedBox(height: 16),
                Text('Diagnostic indication status',
                    style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 8),
                DropdownButtonFormField<String>(
                  initialValue: _indication,
                  isExpanded: true,
                  decoration: const InputDecoration(border: OutlineInputBorder()),
                  items: [
                    for (final entry in _indications.entries)
                      DropdownMenuItem(value: entry.key, child: Text(entry.value)),
                  ],
                  onChanged: (_saving || _saved) ? null : (value) {
                    if (value != null) {
                      setState(() => _indication = value);
                    }
                  },
                ),
                const SizedBox(height: 16),
                for (final entry in _fieldLabels.entries) ...[
                  TextFormField(
                    key: ValueKey('formulation-${entry.key}'),
                    controller: _controllers[entry.key],
                    enabled: !_saving && !_saved,
                    minLines: 2,
                    maxLines: 5,
                    textCapitalization: TextCapitalization.sentences,
                    decoration: InputDecoration(
                      labelText: entry.value,
                      alignLabelWithHint: true,
                      border: const OutlineInputBorder(),
                    ),
                  ),
                  const SizedBox(height: 14),
                ],
                const SizedBox(height: 8),
                FilledButton.icon(
                  onPressed: (_saving || _saved) ? null : _save,
                  icon: _saving
                      ? const SizedBox(width: 18, height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.save_outlined),
                  label: Text(_saving ? 'Saving draft…' : (_saved ? 'Draft saved' : 'Save draft to secure record')),
                ),
              ],
            ),
          ),
        ),
      );

  Widget _importedAssessment(BuildContext context, Map<String, dynamic> source) {
    final payload = source['payload'];
    return Card(
      child: ExpansionTile(
        title: const Text('Imported initial assessment context'),
        subtitle: Text(
          'Reference: ${source['id']} · ${source['form_version']} · signed off',
        ),
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: SelectableText(
              const JsonEncoder.withIndent('  ').convert(payload ?? const {}),
            ),
          ),
        ],
      ),
    );
  }

  Widget _notice(BuildContext context) => Card(
        color: Theme.of(context).colorScheme.surfaceContainerHighest,
        child: const Padding(
          padding: EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Clinician-led assessment only',
                  style: TextStyle(fontWeight: FontWeight.w700)),
              SizedBox(height: 6),
              Text('This is a structured documentation screen. It does not generate a diagnosis, '
                  'calculate risk, score instruments or replace clinical judgement. '
                  'Formal diagnosis requires an appropriately authorised clinician acting within scope.'),
              SizedBox(height: 6),
              Text('Only save through an authenticated, server-authorised clinical record service. '
                  'This screen does not store drafts on the device.'),
            ],
          ),
        ),
      );
}
