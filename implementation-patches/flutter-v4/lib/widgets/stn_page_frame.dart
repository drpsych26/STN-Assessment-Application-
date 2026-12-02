import "package:flutter/material.dart";

/// Keeps clinical forms readable on wide screens while using the full
/// available width on phones. SafeArea is centralised for consistent insets.
class StnPageFrame extends StatelessWidget {
  const StnPageFrame({
    super.key,
    required this.child,
    this.maxWidth = 760,
  });

  final Widget child;
  final double maxWidth;

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: Align(
        alignment: Alignment.topCenter,
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: maxWidth),
          child: SizedBox(width: double.infinity, child: child),
        ),
      ),
    );
  }
}
