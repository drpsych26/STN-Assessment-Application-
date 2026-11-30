import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

typedef CrisisResourcesLoader = Future<Map<String, dynamic>> Function(String? regionId);

/// Displays public crisis contacts. It never scores answers or sends an alert.
class CrisisResourcesPanel extends StatefulWidget {
  const CrisisResourcesPanel({super.key, required this.loadResources});
  final CrisisResourcesLoader loadResources;

  @override
  State<CrisisResourcesPanel> createState() => _CrisisResourcesPanelState();
}

class _CrisisResourcesPanelState extends State<CrisisResourcesPanel> {
  String? _region;
  late Future<Map<String, dynamic>> _future;

  @override
  void initState() {
    super.initState();
    _future = widget.loadResources(null);
  }

  void _choose(String? value) {
    setState(() {
      _region = value;
      _future = widget.loadResources(value);
    });
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<Map<String, dynamic>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting && !snapshot.hasData) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError || !snapshot.hasData) return _fallback();
          return _directory(snapshot.data!);
        },
      );

  Widget _directory(Map<String, dynamic> data) {
    final approval = _asMap(data['approval']);
    final approved = approval['status'] == 'approved' && approval['clinically_approved'] == true;
    final regions = _asMaps(data['regions']);
    final tiers = _asMaps(data['tiers']);
    Map<String, dynamic>? selected;
    for (final region in regions) {
      if (region['id'] == _region) {
        selected = region;
        break;
      }
    }
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      if (!approved)
        _card('Provisional crisis information',
            approval['notice'] as String? ?? 'Contact details require human verification and clinical approval.',
            warning: true),
      _card('Important', data['stn_statement'] as String? ??
          'STN is not an emergency service. Messages are not monitored around the clock.'),
      for (final tier in tiers) _tier(tier),
      if (regions.isNotEmpty) ...[
        Text('Find your local crisis team', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 8),
        DropdownButtonFormField<String>(
          initialValue: _region,
          hint: const Text('Select your region'),
          decoration: const InputDecoration(border: OutlineInputBorder(), labelText: 'Region'),
          items: [for (final r in regions) DropdownMenuItem(
            value: r['id'] as String, child: Text(r['name'] as String? ?? 'Region'))],
          onChanged: _choose,
        ),
        if (selected != null) _regionCard(selected, data),
      ],
    ]);
  }

  Widget _tier(Map<String, dynamic> tier) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(tier['heading'] as String? ?? 'Support',
            style: const TextStyle(fontWeight: FontWeight.w700)),
        if (tier['when'] is String) Text(tier['when'] as String),
        for (final action in _asMaps(tier['actions'])) _action(action),
      ]),
    ),
  );

  Widget _action(Map<String, dynamic> action) {
    final phone = action['phone'] as String?;
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(action['label'] as String? ?? 'Contact service',
            style: const TextStyle(fontWeight: FontWeight.w600)),
        if (phone != null) Text(phone),
        if (action['hours'] is String) Text('Hours: ${action['hours']}'),
        if (action['detail'] is String) Text(action['detail'] as String),
        if (action['sms'] is String) Text('Text: ${action['sms']}'),
        if (phone != null) ...[
          TextButton.icon(
            onPressed: () async {
              await Clipboard.setData(ClipboardData(text: action['tel'] as String? ?? phone));
              if (mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Number copied')),
                );
              }
            },
            icon: const Icon(Icons.copy),
            label: Text('Copy $phone'),
          ),
        ]
      ]),
    );
  }

  Widget _regionCard(Map<String, dynamic> region, Map<String, dynamic> root) {
    final teams = _asMaps(region['teams']);
    return Card(child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (region['status'] != 'verified')
          const Text('Regional details are not independently verified.',
              style: TextStyle(fontWeight: FontWeight.w600)),
        if (teams.isEmpty) Text(root['see_source_text'] as String? ??
            'Check the official directory or call 111.'),
        for (final team in teams) ...[
          Text(team['place'] as String? ?? 'Local crisis team'),
          Text(team['phone'] as String? ?? ''),
          if (team['tel'] is String) ...[
            TextButton(
              onPressed: () async {
                await Clipboard.setData(ClipboardData(text: team['tel'] as String));
                if (mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Number copied')),
                  );
                }
              },
              child: const Text('Copy number'),
            ),
          ]
        ],
      ]),
    ));
  }

  Widget _fallback() => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
    _card('Crisis directory unavailable',
        'If someone is in immediate danger, call 111 now or go to the nearest emergency department. Do not wait for this app.',
        warning: true),
    _card('Talk to someone', '1737 Need to talk? Free call or text 1737. Confirm other contacts using the official New Zealand helplines directory.'),
    _card('Important', 'STN is not an emergency service. Messages and forms are not monitored around the clock.'),
  ]);

  Widget _card(String title, String body, {bool warning = false}) => Card(
    color: warning ? Theme.of(context).colorScheme.errorContainer : null,
    child: Padding(padding: const EdgeInsets.all(16), child: Column(
      crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 4), Text(body),
      ],
    )),
  );

  Map<String, dynamic> _asMap(Object? v) => v is Map<String, dynamic> ? v : {};
  List<Map<String, dynamic>> _asMaps(Object? v) =>
      v is List ? v.whereType<Map<String, dynamic>>().toList() : [];
}
