import 'package:flutter/material.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/theme/app_colors.dart';

/// Deep indigo/blue AI hero card featuring the glossy 3D glassmorphic crystal artwork.
class HomeAiBanner extends StatelessWidget {
  const HomeAiBanner({
    super.key,
    required this.title,
    required this.subtitle,
    required this.buttonLabel,
    required this.isKhmer,
    required this.onStartPlan,
  });

  final String title;
  final String subtitle;
  final String buttonLabel;
  final bool isKhmer;
  final VoidCallback onStartPlan;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(24),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            Color(0xFF1A1268),
            Color(0xFF3927C9),
            Color(0xFF2563EB),
          ],
          stops: [0.0, 0.55, 1.0],
        ),
        boxShadow: [
          BoxShadow(
            color: const Color(0xFF3730A3).withValues(alpha: 0.26),
            blurRadius: 20,
            offset: const Offset(0, 10),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(24),
        child: Stack(
          children: [
            Positioned.fill(
              child: Image.asset(
                AppAssets.homeAiBanner,
                fit: BoxFit.cover,
                alignment: Alignment.centerRight,
                errorBuilder: (_, _, _) => const SizedBox.shrink(),
              ),
            ),
            // Subtle dark scrim on the left keeps white copy crisp at any aspect ratio.
            Positioned.fill(
              child: DecoratedBox(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.centerLeft,
                    end: Alignment.centerRight,
                    colors: [
                      const Color(0xFF150E5C).withValues(alpha: 0.42),
                      Colors.transparent,
                    ],
                    stops: const [0.0, 0.58],
                  ),
                ),
              ),
            ),
            Padding(
              padding: EdgeInsets.fromLTRB(
                22,
                22,
                MediaQuery.sizeOf(context).width < 360 ? 96 : 132,
                22,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      fontSize: 26,
                      fontWeight: FontWeight.w800,
                      color: AppColors.surfaceWhite,
                      height: isKhmer ? 1.42 : 1.2,
                      letterSpacing: isKhmer ? 0 : -0.3,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    subtitle,
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w400,
                      color: AppColors.surfaceWhite.withValues(alpha: 0.92),
                      height: isKhmer ? 1.55 : 1.38,
                    ),
                  ),
                  const SizedBox(height: 18),
                  Material(
                    color: AppColors.surfaceWhite,
                    borderRadius: BorderRadius.circular(999),
                    child: InkWell(
                      borderRadius: BorderRadius.circular(999),
                      onTap: onStartPlan,
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(minHeight: 46),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 18,
                            vertical: 10,
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Flexible(
                                child: Text(
                                  buttonLabel,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                    fontSize: 15,
                                    fontWeight: FontWeight.w700,
                                    color: AppColors.darkNavy,
                                    height: 1.2,
                                  ),
                                ),
                              ),
                              const SizedBox(width: 8),
                              const Icon(
                                Icons.arrow_forward_rounded,
                                size: 18,
                                color: AppColors.darkNavy,
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
