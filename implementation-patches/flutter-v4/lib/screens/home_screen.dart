import "package:flutter/material.dart";

import "../api/api_config.dart";
import "../api/crisis_resources_api.dart";
import "../api/transport_platform.dart";
import "../api/transport.dart";
import "crisis_resources_panel.dart";
import "clinician/clinician_services.dart";
import "clinician/clinician_sign_in_screen.dart";
import "module_screen.dart";
import "results_screen.dart";
import "profiles_screen.dart";
import "whole_person_initial_assessment_screen.dart";

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key, this.apiConfig, this.clinicianServices});

  /// Defaults to the build's dart-defines. With STN_API_ENABLED off (the
  /// default) no clinician sign-in entry is shown and nothing uses the network.
  final ApiConfig? apiConfig;

  /// Test hook; defaults to the platform services for the build.
  final ClinicianServices Function(ApiConfig config)? clinicianServices;

  @override
  Widget build(BuildContext context) {
    final config = apiConfig ?? const ApiConfig.fromEnvironment();
    final width = MediaQuery.sizeOf(context).width;
    final compact = width < 560;

    return Scaffold(
      appBar: AppBar(
        toolbarHeight: 68,
        titleSpacing: compact ? 12 : 20,
        title: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Image.asset(
              "assets/brand/stn-logo-original.png",
              height: 40,
              fit: BoxFit.contain,
              semanticLabel: "Supportive Therapy Network Ltd, Rehab. Right.",
              errorBuilder: (context, error, stackTrace) => const SizedBox.shrink(),
            ),
            const SizedBox(width: 12),
            const Flexible(
              child: Text(
                "Whole Person Assessment",
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.person_outline),
            tooltip: "Profiles",
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const ProfilesScreen()),
            ),
          ),
          IconButton(
            icon: const Icon(Icons.history),
            tooltip: "Results History",
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const ResultsScreen()),
            ),
          ),
          const SizedBox(width: 4),
        ],
      ),
      body: DecoratedBox(
        decoration: const BoxDecoration(
          gradient: RadialGradient(
            center: Alignment(0.78, -0.82),
            radius: 1.35,
            colors: [Color(0xFF391C4E), Color(0xFF08070A)],
            stops: [0, 0.72],
          ),
        ),
        child: SafeArea(
          top: false,
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760),
              child: ListView(
                padding: EdgeInsets.fromLTRB(compact ? 14 : 20, 18, compact ? 14 : 20, 56),
                children: [
                  _heroCard(context),
                  _developmentNotice(context),
                  if (config.enabled) _clinicianEntry(context, config),
                  _sectionHeading(context, "Assessment pathway", "Select the relevant stage to begin."),
                  _assessmentEntry(
                    context,
                    icon: Icons.assignment_outlined,
                    title: "Whole Person Initial Assessment",
                    subtitle: "Part A — 25 core intake items · synthetic-data simulation",
                    onTap: () => Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => const WholePersonInitialAssessmentScreen(),
                      ),
                    ),
                  ),
                  const SizedBox(height: 2),
                  _sectionHeading(context, "Structured screening", "Interim modules; scores are not diagnoses."),
                  _moduleGrid(context),
                  const SizedBox(height: 8),
                  _assessmentEntry(
                    context,
                    icon: Icons.health_and_safety_outlined,
                    title: "Crisis and urgent support",
                    subtitle: "Public support contacts. Regional details may remain provisional.",
                    onTap: () => Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => Scaffold(
                          appBar: AppBar(title: const Text("Crisis and urgent support")),
                          body: const SafeArea(
                            child: SingleChildScrollView(
                              padding: EdgeInsets.all(16),
                              child: CrisisResourcesPanel(loadResources: _loadCrisisResources),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
                  _aboutCard(context),
                  const Padding(
                    padding: EdgeInsets.only(top: 14),
                    child: Text(
                      "SUPPORTIVE THERAPY NETWORK LIMITED  ·  REHAB. RIGHT.",
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 10,
                        letterSpacing: 1.1,
                        color: Color(0xFF9A91A3),
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _heroCard(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(24, 26, 24, 24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            Image.asset(
              "assets/brand/stn-logo-original.png",
              height: 94,
              fit: BoxFit.contain,
              semanticLabel: "Supportive Therapy Network Ltd — Rehab. Right.",
              errorBuilder: (context, error, stackTrace) => const SizedBox.shrink(),
            ),
            const SizedBox(height: 18),
            const Text(
              "DIGITAL CLINICAL WORKSPACE",
              style: TextStyle(
                color: Color(0xFFAF2CFF),
                fontSize: 12,
                fontWeight: FontWeight.w800,
                letterSpacing: 1.1,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              "Two assessments, one intake",
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.displayLarge,
            ),
            const SizedBox(height: 12),
            const Text(
              "The Whole Person Initial Assessment is designed to feed into a "
              "clinician-led diagnostic assessment, with professional review "
              "before any diagnosis is recorded.",
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 18),
            const Wrap(
              alignment: WrapAlignment.center,
              spacing: 8,
              runSpacing: 8,
              children: [
                _PathwayPill(label: "INTAKE"),
                _PathwayPill(label: "SAFETY"),
                _PathwayPill(label: "SCREENING"),
                _PathwayPill(label: "CLINICIAN REVIEW"),
                _PathwayPill(label: "CARE PLAN"),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _developmentNotice(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(Icons.info_outline, color: Color(0xFFF5B942)),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                "Development build — synthetic data only. This application "
                "does not establish a diagnosis or clinical risk disposition. "
                "Do not enter identifiable client information.",
                style: Theme.of(context).textTheme.bodyMedium,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _clinicianEntry(BuildContext context, ApiConfig config) {
    return Card(
      key: const ValueKey("clinician-sign-in-entry"),
      child: ListTile(
        leading: const Icon(Icons.verified_user_outlined, color: Color(0xFFAF2CFF)),
        title: const Text("Clinician sign-in"),
        subtitle: Text(
          config.ready
              ? "Review queue, safety-flag acknowledgement and sign-off · synthetic data only"
              : "Not configured in this build",
        ),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => Navigator.push(
          context,
          MaterialPageRoute(
            builder: (_) => ClinicianSignInScreen(
              services: (clinicianServices ?? ClinicianServices.platform)(config),
            ),
          ),
        ),
      ),
    );
  }

  Widget _sectionHeading(BuildContext context, String title, String subtitle) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(2, 18, 2, 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 3),
          Text(subtitle, style: Theme.of(context).textTheme.bodySmall),
        ],
      ),
    );
  }

  Widget _assessmentEntry(
    BuildContext context, {
    required IconData icon,
    required String title,
    required String subtitle,
    required VoidCallback onTap,
  }) {
    return Card(
      child: ListTile(
        leading: Container(
          width: 42,
          height: 42,
          decoration: BoxDecoration(
            color: const Color(0xFFAF2CFF).withValues(alpha: 0.12),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Icon(icon, color: const Color(0xFFAF2CFF)),
        ),
        title: Text(title, style: Theme.of(context).textTheme.titleMedium),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 4),
          child: Text(subtitle, style: Theme.of(context).textTheme.bodySmall),
        ),
        trailing: const Icon(Icons.chevron_right),
        onTap: onTap,
      ),
    );
  }

  Widget _moduleGrid(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;
    final columns = width >= 620 ? 2 : 1;
    const modules = [
      _ModuleInfo("MDD", "Depression symptom review", Icons.mood_bad_outlined),
      _ModuleInfo("GAD", "Anxiety symptom review", Icons.psychology_outlined),
      _ModuleInfo("PTSD", "Trauma symptom review", Icons.shield_outlined),
      _ModuleInfo("ADHD", "Attention and impulsivity review", Icons.center_focus_strong),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        const gap = 10.0;
        final itemWidth = (constraints.maxWidth - gap * (columns - 1)) / columns;
        return Wrap(
          spacing: gap,
          runSpacing: gap,
          children: modules.map((module) {
            return SizedBox(
              width: itemWidth,
              child: Card(
                margin: EdgeInsets.zero,
                child: InkWell(
                  borderRadius: BorderRadius.circular(14),
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => ModuleScreen(
                        moduleId: module.id,
                        title: module.title,
                      ),
                    ),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Row(
                      children: [
                        Icon(module.icon, color: const Color(0xFFAF2CFF)),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(module.id, style: Theme.of(context).textTheme.titleMedium),
                              const SizedBox(height: 2),
                              Text(module.title, style: Theme.of(context).textTheme.bodySmall),
                            ],
                          ),
                        ),
                        const Icon(Icons.chevron_right, size: 18),
                      ],
                    ),
                  ),
                ),
              ),
            );
          }).toList(),
        );
      },
    );
  }

  Widget _aboutCard(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text("About STN", style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 10),
            const Text(
              "Supportive Therapy Network Limited (STN) is developing an "
              "integrated digital mental-health infrastructure platform "
              "designed to connect assessment, clinical understanding, "
              "appropriate support and recovery.",
            ),
            const SizedBox(height: 10),
            Text(
              "Technology should strengthen professional practice, not replace it. "
              "Diagnostic decisions, clinical formulation, risk management and "
              "treatment recommendations remain subject to professional judgement, "
              "clinical governance and applicable standards.",
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: 12),
            const Text(
              "One person. One connected pathway. A more comprehensive approach to care.",
              style: TextStyle(
                fontStyle: FontStyle.italic,
                color: Color(0xFFA7A2B3),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _PathwayPill extends StatelessWidget {
  const _PathwayPill({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: const Color(0xFF17141C),
        border: Border.all(color: const Color(0x1AFFFFFF)),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        label,
        style: const TextStyle(
          color: Color(0xFFA7A2B3),
          fontSize: 10,
          fontWeight: FontWeight.w800,
          letterSpacing: 0.5,
        ),
      ),
    );
  }
}

class _ModuleInfo {
  const _ModuleInfo(this.id, this.title, this.icon);

  final String id;
  final String title;
  final IconData icon;
}

/// Public crisis directory requests never include identity tokens.
/// Without an explicitly configured HTTPS endpoint/transport, show the safe
/// offline 111/1737 fallback instead of implying the directory loaded.
Future<Map<String, dynamic>> _loadCrisisResources(String? regionId) {
  const configuredBase = String.fromEnvironment("STN_CRISIS_API_BASE_URL");
  if (configuredBase.isEmpty) return Future.error(const TransportUnavailable());
  final uri = Uri.tryParse(configuredBase);
  if (uri == null || uri.scheme != "https" || uri.host.isEmpty) {
    return Future.error(ArgumentError.value(
      configuredBase,
      "STN_CRISIS_API_BASE_URL",
      "An HTTPS URL is required.",
    ));
  }
  return CrisisResourcesApi(
    baseUri: uri,
    transport: createPlatformTransport(),
  ).load(regionId);
}
