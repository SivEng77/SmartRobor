import 'package:flutter/material.dart';
import '../../../core/constants/app_assets.dart';
import '../models/home_models.dart';

/// Data source for the Home dashboard.
/// Swap with `/api/v1/auth/me` and `/api/v1/projects` API calls once connected.
class HomeRepository {
  String getDemoUserName() => 'Lang';

  int getUnreadNotificationCount() => 6;

  BusinessSummaryModel getActiveBusiness() => const BusinessSummaryModel(
        name: 'Rumdol Coffee',
        location: 'Phnom Penh',
        category: 'Café',
        statusKey: 'home_status_planning',
        estimatedCapital: r'$30,000',
        monthlyProfit: r'$2,280',
        launchProgress: 0.33,
        imageAsset: AppAssets.rumdolCoffee,
      );

  List<BusinessToolItem> getBusinessTools() => const [
        BusinessToolItem(
          type: BusinessToolType.finance,
          labelKey: 'home_tool_finance',
          icon: Icons.monetization_on_outlined,
          iconColor: Color(0xFF6D28D9),
          backgroundColor: Color(0xFFF1E9FF),
        ),
        BusinessToolItem(
          type: BusinessToolType.compare,
          labelKey: 'home_tool_compare',
          icon: Icons.balance_rounded,
          iconColor: Color(0xFF0267DF),
          backgroundColor: Color(0xFFE7F1FF),
        ),
        BusinessToolItem(
          type: BusinessToolType.report,
          labelKey: 'home_tool_report',
          icon: Icons.assessment_outlined,
          iconColor: Color(0xFF059669),
          backgroundColor: Color(0xFFE5F7EC),
        ),
        BusinessToolItem(
          type: BusinessToolType.health,
          labelKey: 'home_tool_health',
          icon: Icons.monitor_heart_outlined,
          iconColor: Color(0xFFDB2777),
          backgroundColor: Color(0xFFFDE8F1),
        ),
      ];
}
