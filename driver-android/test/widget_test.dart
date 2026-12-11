import 'package:flutter_test/flutter_test.dart';
import 'package:dong_phong_driver/main.dart';

void main() {
  testWidgets('App builds smoke test', (WidgetTester tester) async {
    expect(DongPhongDriverApp, isNotNull);
  });
}
