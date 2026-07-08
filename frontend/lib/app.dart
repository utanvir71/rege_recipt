import 'package:flutter/material.dart';

import 'screens/home_screen.dart';
import 'services/api_client.dart';

class RageReceiptApp extends StatelessWidget {
  const RageReceiptApp({
    required this.apiClient,
    super.key,
  });

  final ApiClient apiClient;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'RageReceipt',
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xffd8343a),
          primary: const Color(0xffd8343a),
          secondary: const Color(0xff147d64),
        ),
        scaffoldBackgroundColor: const Color(0xfff8f8f6),
        fontFamily: 'monospace',
      ),
      home: HomeScreen(apiClient: apiClient),
    );
  }
}
