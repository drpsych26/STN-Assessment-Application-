import "package:flutter/material.dart";

import "../../widgets/stn_page_frame.dart";

import "clinician_services.dart";
import "record_detail_screen.dart";
import "../clinical_formulation_screen.dart";
import "review_queue_screen.dart";
import "synthetic_initial_intake_screen.dart";

/// Signed-in landing page: who the server says you are, and where to go next.
class ClinicianHomeScreen extends StatefulWidget {
  const ClinicianHomeScreen({super.key, required this.services});

  final ClinicianServices services;

  @override
  State<ClinicianHomeScreen> createState() => _ClinicianHomeScreenState();
}

class _ClinicianHomeScreenState extends State<ClinicianHomeScreen> {
  late Future<Map<String, dynamic>> _access;
  final _reference = TextEditingController();
  final _clientId = TextEditingController();
  final _initialAssessmentId = TextEditingController();

  @override
  void initState() {
    super.initState();
    _access = widget.services.client.access();
  }

  @override
  void dispose() {
    _reference.dispose();
    _clientId.dispose();
    _initialAssessmentId.dispose();
    super.dispose();
  }

  Future<void> _signOut() async {
    await widget.services.auth.signOut();
    if (mounted) Navigator.of(context).popUntil((route) => route.isFirst);
  }

  void _open(List<String> roles) {
    final id = _reference.text.trim();
    if (id.isEmpty) return;
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => RecordDetailScreen(
          services: widget.services,
          assessmentId: id,
          roles: roles,
        ),
      ),
    );
  }

  Future<void> _startFormulation() async {
    final clientId = _clientId.text.trim();
    final initialId = _initialAssessmentId.text.trim();
    if (clientId.isEmpty || initialId.isEmpty) return;
    try {
      final initial = await widget.services.client.assessment(initialId);
      if (initial["client_id"] != clientId ||
          initial["state"] != "signed_off" ||
          initial["form_id"] != "whole_person_initial") {
        throw StateError(
          "Choose a signed-off Whole Person Initial Assessment for this client.",
        );
      }
      if (!mounted) return;
      await Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => ClinicalFormulationScreen(
            initialAssessment: initial,
            saveDraft: (payload) async {
              await widget.services.client.createAssessment(
                clientId: clientId,
                formId: "second_stage_clinical_formulation",
                formVersion: "1.0",
                payload: payload,
                parentAssessmentId: initialId,
              );
            },
          ),
        ),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(error.toString())),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Clinician workspace"),
        actions: [
          IconButton(
            key: const ValueKey("clinician-sign-out"),
            icon: const Icon(Icons.logout),
            tooltip: "Sign out",
            onPressed: _signOut,
          ),
        ],
      ),
      body: StnPageFrame(
        child: FutureBuilder<Map<String, dynamic>>(
        future: _access,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Padding(
              padding: const EdgeInsets.all(16),
              child: Text(snapshot.error.toString()),
            );
          }
          final access = snapshot.data!;
          final roles = [for (final r in (access["roles"] as List? ?? [])) "$r"];
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 22, 16, 18),
            child: Center(
              child: Image.asset(
                "assets/brand/stn-logo-original.png",
                height: 64,
                fit: BoxFit.contain,
                semanticLabel: "Supportive Therapy Network Ltd — Rehab. Right.",
              ),
            ),
          ),
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text(syntheticDataNotice),
                ),
              ),
              Card(
                child: ListTile(
                  leading: const Icon(Icons.badge_outlined),
                  title: Text("Signed in as ${access["subject"]}"),
                  subtitle: Text(
                    "Organisation: ${access["organisation"] ?? "not assigned"}\n"
                    "Roles: ${roles.isEmpty ? "none" : roles.join(", ")} · "
                    "MFA: ${access["mfa"] == true ? "yes" : "no"}",
                  ),
                ),
              ),
              if (roles.contains("clinician"))
                Card(
                  child: ListTile(
                    key: const ValueKey("start-synthetic-initial-intake"),
                    leading: const Icon(Icons.assignment_ind_outlined),
                    title: const Text("New synthetic Whole Person intake"),
                    subtitle: const Text("Create a synthetic case and submit a 25-item intake to the non-production API"),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => SyntheticInitialIntakeScreen(
                          services: widget.services,
                        ),
                      ),
                    ),
                  ),
                ),
              if (roles.contains("reviewer"))
                Card(
                  child: ListTile(
                    key: const ValueKey("clinician-review-queue-entry"),
                    leading: const Icon(Icons.fact_check_outlined),
                    title: const Text("Review queue"),
                    subtitle: const Text("Submitted work awaiting clinician review"),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => ReviewQueueScreen(
                          services: widget.services,
                          roles: roles,
                        ),
                      ),
                    ),
                  ),
                ),
              if (roles.contains("clinician"))
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text("Start Stage 2 clinical formulation"),
                        const SizedBox(height: 4),
                        const Text("Enter a client record reference. The API checks that you own the record."),
                        TextField(
                          controller: _clientId,
                          decoration: const InputDecoration(labelText: "Client record reference"),
                        ),
                        const SizedBox(height: 8),
                        TextField(
                          controller: _initialAssessmentId,
                          decoration: const InputDecoration(labelText: "Signed-off initial assessment reference"),
                        ),
                        const SizedBox(height: 8),
                        OutlinedButton(
                          key: const ValueKey("start-stage2-formulation"),
                          onPressed: _startFormulation,
                          child: const Text("Start formulation"),
                        ),
                      ],
                    ),
                  ),
                ),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text("Open an assessment by reference"),
                      TextField(
                        controller: _reference,
                        decoration: const InputDecoration(
                          labelText: "Assessment reference",
                        ),
                      ),
                      const SizedBox(height: 8),
                      OutlinedButton(
                        onPressed: () => _open(roles),
                        child: const Text("Open"),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          );
        },
      )),
    );
  }
}
