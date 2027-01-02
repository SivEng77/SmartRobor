import 'package:flutter/material.dart';
import '../../../core/theme/app_colors.dart';
import '../models/language_model.dart';

/// Selectable card matching the English / Khmer language picker design.
class LanguageOptionCard extends StatefulWidget {
  const LanguageOptionCard({
    super.key,
    required this.language,
    required this.isSelected,
    required this.onTap,
  });

  final LanguageModel language;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  State<LanguageOptionCard> createState() => _LanguageOptionCardState();
}

class _LanguageOptionCardState extends State<LanguageOptionCard> {
  bool _isPressed = false;

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    final isSelected = widget.isSelected;
    final language = widget.language;
    return AnimatedScale(
      scale: _isPressed ? 0.98 : 1.0,
      duration: disableAnimations
          ? Duration.zero
          : const Duration(milliseconds: 110),
      curve: Curves.easeOutCubic,
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: widget.onTap,
          onHighlightChanged: (highlighted) {
            if (_isPressed != highlighted) {
              setState(() => _isPressed = highlighted);
            }
          },
          borderRadius: BorderRadius.circular(16),
          child: AnimatedContainer(
            // Respect reduced-motion accessibility setting by bypassing implicit transitions.
            duration: disableAnimations
                ? Duration.zero
                : const Duration(milliseconds: 220),
            curve: Curves.easeOutCubic,
            constraints: const BoxConstraints(minHeight: 72),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
            decoration: BoxDecoration(
              color: isSelected
                  ? AppColors.selectedCardFill
                  : AppColors.surfaceWhite,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(
                color: isSelected
                    ? AppColors.primaryBlue
                    : AppColors.cardBorder,
                width: isSelected ? 1.5 : 1.0,
              ),
              boxShadow: [
                BoxShadow(
                  color: isSelected
                      ? AppColors.primaryBlue.withValues(alpha: 0.14)
                      : Colors.black.withValues(alpha: 0.04),
                  blurRadius: isSelected ? 14 : 8,
                  offset: Offset(0, isSelected ? 4 : 2),
                ),
              ],
            ),
            child: Row(
              children: [
                _LanguageCodeBadge(
                  languageCode: language.code,
                  isSelected: isSelected,
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        language.title,
                        style: const TextStyle(
                          fontSize: 16.5,
                          fontWeight: FontWeight.w700,
                          height: 1.3,
                          color: AppColors.primaryBlue,
                        ),
                      ),
                      const SizedBox(height: 3),
                      Text(
                        language.subtitle,
                        style: const TextStyle(
                          fontSize: 13.5,
                          height: 1.3,
                          color: AppColors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
                _SelectionIndicator(isSelected: isSelected),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _SelectionIndicator extends StatelessWidget {
  const _SelectionIndicator({required this.isSelected});

  final bool isSelected;

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    final animDuration = disableAnimations
        ? Duration.zero
        : const Duration(milliseconds: 180);
    return AnimatedContainer(
      duration: animDuration,
      curve: Curves.easeOutCubic,
      width: 26,
      height: 26,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: isSelected ? AppColors.primaryBlue : Colors.transparent,
        border: Border.all(
          color: isSelected ? AppColors.primaryBlue : const Color(0xFFCBD5E1),
          width: 1.75,
        ),
      ),
      child: AnimatedSwitcher(
        duration: animDuration,
        transitionBuilder: (child, animation) => ScaleTransition(
          scale: CurvedAnimation(parent: animation, curve: Curves.easeOutBack),
          child: FadeTransition(opacity: animation, child: child),
        ),
        child: isSelected
            ? const Icon(
                Icons.check_rounded,
                key: ValueKey('selected'),
                size: 17,
                color: Colors.white,
              )
            : const SizedBox.shrink(key: ValueKey('unselected')),
      ),
    );
  }
}

class _LanguageCodeBadge extends StatelessWidget {
  const _LanguageCodeBadge({
    required this.languageCode,
    required this.isSelected,
  });

  final String languageCode;
  final bool isSelected;

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    // Bypass color transition when the platform requests reduced motion.
    final animDuration = disableAnimations
        ? Duration.zero
        : const Duration(milliseconds: 220);
    return AnimatedContainer(
      duration: animDuration,
      curve: Curves.easeOutCubic,
      width: 44,
      height: 44,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: isSelected ? AppColors.primaryBlue : AppColors.skyMid,
      ),
      alignment: Alignment.center,
      child: AnimatedDefaultTextStyle(
        duration: animDuration,
        curve: Curves.easeOutCubic,
        style: TextStyle(
          fontSize: 13.5,
          fontWeight: FontWeight.w700,
          color: isSelected ? Colors.white : AppColors.primaryBlue,
        ),
        child: Text(languageCode.toUpperCase()),
      ),
    );
  }
}
