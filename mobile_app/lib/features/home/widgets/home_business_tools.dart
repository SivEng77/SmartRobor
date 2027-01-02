import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/theme/app_colors.dart';
import '../models/home_models.dart';

/// 4-column evenly spaced Business Tools shortcut row.
class HomeBusinessTools extends StatelessWidget {
  const HomeBusinessTools({
    super.key,
    required this.tools,
    required this.isKhmer,
    required this.onToolTap,
  });

  final List<BusinessToolItem> tools;
  final bool isKhmer;
  final ValueChanged<BusinessToolItem> onToolTap;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (var i = 0; i < tools.length; i++) ...[
          Expanded(
            child: _ToolTile(
              item: tools[i],
              isKhmer: isKhmer,
              onTap: () => onToolTap(tools[i]),
            ),
          ),
          if (i < tools.length - 1) const SizedBox(width: 10),
        ],
      ],
    );
  }
}

class _ToolTile extends StatelessWidget {
  const _ToolTile({
    required this.item,
    required this.isKhmer,
    required this.onTap,
  });

  final BusinessToolItem item;
  final bool isKhmer;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      borderRadius: BorderRadius.circular(18),
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 60,
              height: 60,
              decoration: BoxDecoration(
                color: item.backgroundColor,
                borderRadius: BorderRadius.circular(18),
              ),
              child: Icon(item.icon, size: 28, color: item.iconColor),
            ),
            const SizedBox(height: 8),
            Text(
              item.labelKey.tr,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 13.5,
                fontWeight: FontWeight.w700,
                color: AppColors.darkNavy,
                height: isKhmer ? 1.4 : 1.25,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
