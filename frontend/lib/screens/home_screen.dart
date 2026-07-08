import 'package:flutter/material.dart';

import '../models/health_status.dart';
import '../services/api_client.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({
    required this.apiClient,
    super.key,
  });

  final ApiClient apiClient;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _rantController = TextEditingController();
  HealthStatus? _healthStatus;
  bool _healthFailed = false;

  @override
  void initState() {
    super.initState();
    _loadHealth();
  }

  @override
  void dispose() {
    _rantController.dispose();
    super.dispose();
  }

  Future<void> _loadHealth() async {
    try {
      final status = await widget.apiClient.fetchHealth();
      if (!mounted) {
        return;
      }
      setState(() {
        _healthStatus = status;
        _healthFailed = false;
      });
    } catch (_) {
      if (!mounted) {
        return;
      }
      setState(() {
        _healthFailed = true;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: const Text('RageReceipt'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: _HealthChip(
              online: _healthStatus?.database == 'ok' && !_healthFailed,
            ),
          ),
        ],
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextField(
              controller: _rantController,
              maxLength: 500,
              minLines: 5,
              maxLines: 8,
              decoration: const InputDecoration(
                labelText: 'What happened?',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: () {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text('Receipt generation starts in Phase 1.'),
                  ),
                );
              },
              icon: const Icon(Icons.receipt_long),
              label: const Text('Generate Receipt'),
            ),
            const SizedBox(height: 20),
            DecoratedBox(
              decoration: BoxDecoration(
                color: Colors.white,
                border: Border.all(color: colorScheme.outlineVariant),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Padding(
                padding: EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'INCIDENT REPORT',
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                    Text('AI-selected layout preview'),
                    Divider(height: 24),
                    _CardSection(
                      label: 'STATUS',
                      value: 'pending emotional audit',
                    ),
                    _CardSection(label: 'FINE', value: 'one glass of water'),
                    _CardSection(label: 'ACTION', value: 'do not text yet'),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _HealthChip extends StatelessWidget {
  const _HealthChip({required this.online});

  final bool online;

  @override
  Widget build(BuildContext context) {
    final color = online ? const Color(0xff147d64) : const Color(0xff8a6a00);

    return Chip(
      avatar: Icon(
        online ? Icons.check_circle : Icons.error_outline,
        color: color,
        size: 18,
      ),
      label: Text(online ? 'API' : 'API'),
      side: BorderSide(color: color),
    );
  }
}

class _CardSection extends StatelessWidget {
  const _CardSection({
    required this.label,
    required this.value,
  });

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 88,
            child: Text(
              label,
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
          ),
          Expanded(child: Text(value)),
        ],
      ),
    );
  }
}
