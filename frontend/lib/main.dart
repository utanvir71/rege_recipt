import 'package:flutter/material.dart';

import 'app.dart';
import 'services/api_client.dart';

void main() {
  runApp(
    RageReceiptApp(
      apiClient: ApiClient.fromEnvironment(),
    ),
  );
}
