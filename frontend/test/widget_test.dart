import 'package:flutter_test/flutter_test.dart';
import 'package:ragereceipt/app.dart';
import 'package:ragereceipt/services/api_client.dart';

void main() {
  testWidgets('renders the RageReceipt app shell', (tester) async {
    await tester.pumpWidget(
      RageReceiptApp(
        apiClient: ApiClient(baseUrl: 'http://localhost:8000/api'),
      ),
    );

    expect(find.text('RageReceipt'), findsOneWidget);
    expect(find.text('Generate Receipt'), findsOneWidget);
    expect(find.text('What happened?'), findsOneWidget);
  });
}
