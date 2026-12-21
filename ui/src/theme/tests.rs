#[test]
fn colours_are_linearised_from_srgb() {
    let c = super::beam_blue(); // 0x3b82f6
    assert!((c.r - 0.0437).abs() < 0.0005 && (c.b - 0.9216).abs() < 0.001 && c.a == 1.0);
    assert_eq!(super::pill_rim_top().r, 1.0);
}
