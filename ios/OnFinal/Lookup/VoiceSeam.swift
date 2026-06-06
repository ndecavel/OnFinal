import Foundation

// Deferred voice layer (§8) — documented seam, intentionally NOT built in v1.
//
// The single runtime entry point stays `AirportRepository.resolveIdentifier`.
// The future voice path plugs in *in front* of it without changing anything
// downstream:
//
//     SFSpeechRecognizer (requiresOnDeviceRecognition = true)
//       → push-to-talk transcript
//       → NATOPhoneticParser.parse(transcript) -> "KCXP"
//       → repository.resolveIdentifier("KCXP")   // unchanged from v1
//
// Known hard part for later: Apple's on-device STT often transcribes phonetic
// words as ordinary English ("Kilo Charlie X-ray Papa" → "kill o charlie
// x-ray papa"), so the parser will need fuzzy NATO-word matching. Out of scope
// now; this protocol records the contract so v1's design isn't painted into a
// corner.

/// Converts a spoken/typed phonetic transcript into a candidate identifier
/// string suitable for `resolveIdentifier`. No implementation in v1.
protocol IdentifierSource {
    func identifier(from transcript: String) -> String
}
