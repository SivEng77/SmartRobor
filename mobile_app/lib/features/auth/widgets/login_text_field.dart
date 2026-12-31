import 'package:flutter/material.dart';
import '../../../core/theme/app_colors.dart';

/// Styled input field matching the Login design: rounded icon badge, soft fill
/// when unfocused, and crisp blue double-ring glow when focused.
class LoginTextField extends StatelessWidget {
  const LoginTextField({
    super.key,
    required this.label,
    required this.hintText,
    required this.controller,
    required this.focusNode,
    required this.prefixIcon,
    required this.isFocused,
    required this.isKhmer,
    this.errorText,
    this.obscureText = false,
    this.keyboardType,
    this.textInputAction,
    this.autofillHints,
    this.onChanged,
    this.onSubmitted,
    this.suffix,
  });

  final String label;
  final String hintText;
  final TextEditingController controller;
  final FocusNode focusNode;
  final IconData prefixIcon;
  final bool isFocused;
  final bool isKhmer;
  final String? errorText;
  final bool obscureText;
  final TextInputType? keyboardType;
  final TextInputAction? textInputAction;
  final Iterable<String>? autofillHints;
  final ValueChanged<String>? onChanged;
  final ValueChanged<String>? onSubmitted;
  final Widget? suffix;

  @override
  Widget build(BuildContext context) {
    final hasError = errorText != null && errorText!.isNotEmpty;
    final disableAnimations = MediaQuery.disableAnimationsOf(context);

    final Color fillColor = isFocused
        ? AppColors.surfaceWhite
        : AppColors.inputFill;
    final Color borderColor = hasError
        ? AppColors.errorRed
        : isFocused
            ? AppColors.inputFocusBorder
            : AppColors.cardBorder;
    final double borderWidth = isFocused || hasError ? 1.4 : 1.0;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: TextStyle(
            fontSize: 13.5,
            fontWeight: FontWeight.w700,
            color: AppColors.darkNavy,
            height: isKhmer ? 1.45 : 1.3,
          ),
        ),
        const SizedBox(height: 8),
        AnimatedContainer(
          duration: disableAnimations
              ? Duration.zero
              : const Duration(milliseconds: 180),
          curve: Curves.easeOutCubic,
          constraints: const BoxConstraints(minHeight: 54),
          decoration: BoxDecoration(
            color: fillColor,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: borderColor, width: borderWidth),
            boxShadow: isFocused && !hasError
                ? const [
                    BoxShadow(
                      color: AppColors.inputFocusRing,
                      spreadRadius: 3.0,
                      blurRadius: 0,
                    ),
                  ]
                : hasError && isFocused
                    ? [
                        BoxShadow(
                          color: AppColors.errorRed.withValues(alpha: 0.18),
                          spreadRadius: 3.0,
                          blurRadius: 0,
                        ),
                      ]
                    : null,
          ),
          child: Row(
            children: [
              const SizedBox(width: 10),
              AnimatedContainer(
                duration: disableAnimations
                    ? Duration.zero
                    : const Duration(milliseconds: 180),
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  color: isFocused
                      ? AppColors.inputIconFocusedFill
                      : AppColors.inputIconFill,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(
                  prefixIcon,
                  size: 19,
                  color: hasError ? AppColors.errorRed : AppColors.primaryBlue,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: TextField(
                  controller: controller,
                  focusNode: focusNode,
                  obscureText: obscureText,
                  keyboardType: keyboardType,
                  textInputAction: textInputAction,
                  autofillHints: autofillHints,
                  onChanged: onChanged,
                  onSubmitted: onSubmitted,
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w400,
                    color: AppColors.textPrimary,
                    height: isKhmer ? 1.45 : 1.25,
                  ),
                  cursorColor: AppColors.primaryBlue,
                  decoration: InputDecoration(
                    isDense: true,
                    hintText: hintText,
                    hintStyle: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w400,
                      color: AppColors.textSecondary,
                      height: isKhmer ? 1.45 : 1.25,
                    ),
                    border: InputBorder.none,
                    enabledBorder: InputBorder.none,
                    focusedBorder: InputBorder.none,
                    contentPadding: EdgeInsets.symmetric(
                      vertical: 15,
                      horizontal: 0,
                    ),
                  ),
                ),
              ),
              if (suffix != null)
                suffix!
              else
                const SizedBox(width: 14),
            ],
          ),
        ),
        if (hasError) ...[
          const SizedBox(height: 6),
          Padding(
            padding: const EdgeInsets.only(left: 4),
            child: Text(
              errorText!,
              style: TextStyle(
                fontSize: 13.5,
                fontWeight: FontWeight.w400,
                color: AppColors.errorRed,
                height: isKhmer ? 1.45 : 1.3,
              ),
            ),
          ),
        ],
      ],
    );
  }
}
