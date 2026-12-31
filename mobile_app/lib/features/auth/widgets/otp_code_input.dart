import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../../core/theme/app_colors.dart';

/// 6-digit OTP input row powered by a single hidden [TextField] so numeric
/// keyboard entry, paste, backspace, and autofill work seamlessly.
class OtpCodeInput extends StatelessWidget {
  const OtpCodeInput({
    super.key,
    required this.controller,
    required this.focusNode,
    required this.code,
    required this.isFocused,
    required this.hasError,
    required this.onChanged,
    required this.onTap,
    this.length = 6,
  });

  final TextEditingController controller;
  final FocusNode focusNode;
  final String code;
  final bool isFocused;
  final bool hasError;
  final ValueChanged<String> onChanged;
  final VoidCallback onTap;
  final int length;

  @override
  Widget build(BuildContext context) {
    final screenWidth = MediaQuery.sizeOf(context).width;
    final gap = screenWidth < 360 ? 6.0 : 10.0;
    final disableAnimations = MediaQuery.disableAnimationsOf(context);

    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: onTap,
      child: Stack(
        alignment: Alignment.center,
        children: [
          Row(
            children: [
              for (var i = 0; i < length; i++) ...[
                Expanded(
                  child: _OtpDigitBox(
                    digit: i < code.length ? code[i] : '',
                    isActive: isFocused &&
                        (i == code.length ||
                            (code.length == length && i == length - 1)),
                    hasError: hasError,
                    disableAnimations: disableAnimations,
                  ),
                ),
                if (i < length - 1) SizedBox(width: gap),
              ],
            ],
          ),
          Positioned.fill(
            child: Opacity(
              opacity: 0.0,
              child: TextField(
                controller: controller,
                focusNode: focusNode,
                keyboardType: TextInputType.number,
                textInputAction: TextInputAction.done,
                autofillHints: const [AutofillHints.oneTimeCode],
                showCursor: false,
                enableInteractiveSelection: false,
                inputFormatters: [
                  FilteringTextInputFormatter.digitsOnly,
                  LengthLimitingTextInputFormatter(length),
                ],
                onChanged: onChanged,
                decoration: const InputDecoration(
                  border: InputBorder.none,
                  counterText: '',
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _OtpDigitBox extends StatelessWidget {
  const _OtpDigitBox({
    required this.digit,
    required this.isActive,
    required this.hasError,
    required this.disableAnimations,
  });

  final String digit;
  final bool isActive;
  final bool hasError;
  final bool disableAnimations;

  @override
  Widget build(BuildContext context) {
    final Color borderColor = hasError
        ? AppColors.errorRed.withValues(alpha: 0.78)
        : isActive
            ? AppColors.primaryBlue
            : const Color(0xFFDCE4EE);
    final double borderWidth = hasError
        ? 1.25
        : isActive
            ? 1.6
            : 1.0;

    return AnimatedContainer(
      duration: disableAnimations
          ? Duration.zero
          : const Duration(milliseconds: 160),
      height: 58,
      decoration: BoxDecoration(
        color: AppColors.surfaceWhite,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: borderColor, width: borderWidth),
        boxShadow: hasError
            ? [
                BoxShadow(
                  color: AppColors.errorRed.withValues(alpha: 0.16),
                  blurRadius: 8,
                  offset: const Offset(0, 2),
                ),
              ]
            : isActive
                ? const [
                    BoxShadow(
                      color: AppColors.inputFocusRing,
                      spreadRadius: 2.5,
                      blurRadius: 0,
                    ),
                  ]
                : [
                    BoxShadow(
                      color: Colors.black.withValues(alpha: 0.03),
                      blurRadius: 4,
                      offset: const Offset(0, 1),
                    ),
                  ],
      ),
      alignment: Alignment.center,
      child: Text(
        digit,
        style: TextStyle(
          fontSize: 20,
          fontWeight: FontWeight.w700,
          color: hasError ? AppColors.errorRed : AppColors.darkNavy,
          height: 1.0,
        ),
      ),
    );
  }
}
