use rune_fx::Shape;

use super::constants::{BACKDROP, DROP, GLASS};
use super::drop_shape::drop_shape;
use super::layer::layer;
use super::tab_drop::TabDrop;

#[test]
fn each_effect_kind_has_a_layer_and_others_are_left_to_rune() {
    let shape = || Shape::rounded(0.0, 0.0, 100.0, 40.0, 10.0);
    for kind in [BACKDROP, GLASS, DROP] {
        assert!(layer(kind, [50.0, 20.0, 16.0, 0.7], shape(), 0.0).is_some(), "kind {kind}");
    }
    assert!(layer(0, [0.0; 4], shape(), 0.0).is_none());
}

#[test]
fn the_drop_slides_between_bubble_centres_and_belongs_to_the_nearest() {
    // Two bubbles 30 px high, centred at x = 50 and x = 170, given in any order.
    let bar = [(1.0, [120.0, 10.0, 100.0, 30.0]), (0.0, [0.0, 10.0, 100.0, 30.0])];
    let (tab, [x, y, r]) = drop_shape(&bar, 0.0).unwrap();
    assert_eq!((tab, x, y), (0, 50.0, 25.0));
    assert!(r > 15.0, "a little taller than its bubble, so it bulges");
    let (tab, [x, ..]) = drop_shape(&bar, 0.75).unwrap();
    assert_eq!((tab, x), (1, 140.0));
    assert_eq!(drop_shape(&bar, 9.0).unwrap().0, 1, "clamped to the last tab");
    assert!(drop_shape(&[], 0.0).is_none());
}

#[test]
fn the_drop_eases_to_its_tab_then_stops_asking_for_frames() {
    let mut drop = TabDrop::default();
    assert!(!drop.ease(2, 0.0), "the first frame puts it on its tab");
    assert_eq!(drop.shown(2, false), 2.0);
    let mut now = 0.0;
    while drop.ease(0, now) {
        now += 1.0 / 60.0;
        assert!(now < 2.0, "settles within two seconds");
    }
    assert_eq!(drop.at, Some(0.0));
    assert_eq!(drop.shown(3, true), 3.0, "reduced motion: the drop jumps");
}
