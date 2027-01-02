import 'package:flutter/material.dart';

/// Summary shown inside the "Your business" card on the Home screen.
class BusinessSummaryModel {
  const BusinessSummaryModel({
    required this.name,
    required this.location,
    required this.category,
    required this.statusKey,
    required this.estimatedCapital,
    required this.monthlyProfit,
    required this.launchProgress,
    required this.imageAsset,
  });

  final String name;
  final String location;
  final String category;
  final String statusKey;
  final String estimatedCapital;
  final String monthlyProfit;
  final double launchProgress;
  final String imageAsset;

  int get launchProgressPercent => (launchProgress.clamp(0.0, 1.0) * 100).round();
}

/// Supported tool shortcuts shown under "Business tools".
enum BusinessToolType { finance, compare, report, health }

/// Presentation metadata for one tile in the "Business tools" grid.
class BusinessToolItem {
  const BusinessToolItem({
    required this.type,
    required this.labelKey,
    required this.icon,
    required this.iconColor,
    required this.backgroundColor,
  });

  final BusinessToolType type;
  final String labelKey;
  final IconData icon;
  final Color iconColor;
  final Color backgroundColor;
}
