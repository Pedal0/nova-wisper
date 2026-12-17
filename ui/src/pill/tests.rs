use rune::Color;

use crate::protocol::In;
use crate::theme;

use super::beam_color::beam_color;
use super::phase::Phase;
use super::pill::Pill;
use super::shape_width::shape_width;

fn text(s: &str) -> In {
    In::PillText { text: s.into() }
}

#[test]
fn flash_hide_is_cancelled_by_text() {
    let mut pill = Pill::default();
    assert_eq!(pill.apply(&In::PillFlash { text: "Nova en pause".into(), ms: 100 }, 0.0), Some(true));
    pill.apply(&text("Bonjour"), 0.05);
    assert_eq!(pill.tick(0.2), None);
    assert!(pill.visible);
}

#[test]
fn flash_fades_out_then_hides() {
    let mut pill = Pill::default();
    pill.apply(&In::PillFlash { text: "Nova prête".into(), ms: 1000 }, 0.0);
    // 60 fps, as the overlay polls while shown.
    let hidden_at = (1..200).map(|k| k as f64 * 0.016).find(|&now| pill.tick(now) == Some(false));
    assert!(!pill.visible);
    let hidden_at = hidden_at.expect("the pill never hid");
    assert!((hidden_at - 1.336).abs() < 0.04, "hidden at {hidden_at}");
}

#[test]
fn text_is_typed_one_char_per_26_ms() {
    let mut pill = Pill::default();
    pill.apply(&In::PillShow, 0.0);
    pill.apply(&text("abc"), 0.0);
    assert_eq!(pill.label(), "");
    pill.tick(0.027);
    assert_eq!(pill.label(), "a");
    pill.tick(1.0);
    assert_eq!(pill.label(), "abc");
}

#[test]
fn a_correction_keeps_the_common_prefix() {
    let mut pill = Pill::default();
    pill.apply(&In::PillShow, 0.0);
    pill.apply(&text("Bonjour à tous"), 0.0);
    pill.tick(10.0);
    pill.apply(&text("Bonjour à toi"), 10.0);
    assert_eq!(pill.label(), "Bonjour à to");
    pill.apply(&text("Bonjour"), 10.0);
    assert_eq!(pill.label(), "Bonjour");
}

#[test]
fn hide_fades_then_clears_the_text() {
    let mut pill = Pill::default();
    pill.apply(&In::PillShow, 0.0);
    pill.apply(&text("Bonjour"), 0.0);
    pill.tick(1.0);
    assert_eq!(pill.apply(&In::PillHide, 1.0), None);
    assert_eq!(pill.tick(1.2), None);
    assert_eq!(pill.tick(1.5), Some(false));
    assert_eq!(pill.label(), "");
}

#[test]
fn appears_in_about_336_ms() {
    let mut pill = Pill::default();
    pill.apply(&In::PillShow, 0.0);
    pill.tick(0.168);
    assert!((pill.progress() - 0.5).abs() < 0.01 && !pill.formed());
    pill.tick(0.4);
    assert!(pill.progress() == 1.0 && pill.formed());
}

#[test]
fn morph_width_eases_from_drop_to_pill() {
    let drop = 48.0 * 0.82;
    assert!((shape_width(0.0, 210.0, 48.0) - drop).abs() < 0.01);
    assert!((shape_width(0.5, 210.0, 48.0) - (drop + 0.5 * (210.0 - drop))).abs() < 0.01);
    assert_eq!(shape_width(1.0, 210.0, 48.0), 210.0);
}

#[test]
fn the_beam_fades_at_both_ends_and_blends_its_colours() {
    let (tail, middle, head) = (beam_color(0.0), beam_color(0.5), beam_color(1.0));
    assert!(tail.a < 0.01 && head.a < 0.01 && middle.a > 0.99);
    assert_eq!((middle.r, middle.b), (theme::beam_violet().r, theme::beam_violet().b));
    // Neighbouring dashes differ only a little, so no step shows.
    let step = |a: Color, b: Color| (a.r - b.r).abs().max((a.g - b.g).abs()).max((a.b - b.b).abs());
    assert!((0..13).all(|i| step(beam_color(i as f32 / 14.0), beam_color((i + 1) as f32 / 14.0)) < 0.2));
}

#[test]
fn listening_until_something_is_heard() {
    let mut pill = Pill::default();
    pill.apply(&In::PillShow, 0.0);
    assert_eq!((pill.phase, pill.placeholder()), (Phase::Listening, Some("Je vous écoute…")));
    pill.apply(&text("Bonjour"), 0.0);
    assert_eq!((pill.phase, pill.placeholder()), (Phase::Preview, None));
}

fn phase(name: &str, text: Option<&str>) -> In {
    In::PillPhase { phase: name.into(), text: text.map(Into::into) }
}

#[test]
fn stages_after_release_are_paced_then_the_pill_hides() {
    let mut pill = Pill::default();
    pill.apply(&In::PillShow, 0.0);
    pill.apply(&text("bonjour"), 0.0);
    // The orchestrator sends them all at once: typing does not wait for the pill.
    for msg in [phase("processing", None), phase("final", Some("Bonjour.")), phase("inserting", None), phase("inserted", None)] {
        pill.apply(&msg, 1.0);
    }
    assert_eq!(pill.phase, Phase::Processing);
    pill.tick(1.1);
    assert_eq!(pill.phase, Phase::Processing);
    pill.tick(1.25);
    assert_eq!(pill.phase, Phase::Final);
    pill.tick(2.0);
    assert_eq!(pill.label(), "Bonjour.");
    assert_eq!(pill.phase, Phase::Inserting);
    pill.tick(2.3);
    assert_eq!(pill.phase, Phase::Inserted);
    assert!(pill.visible);
    pill.tick(3.5);
    assert!(!pill.visible);
}

#[test]
fn an_empty_final_says_so() {
    let mut pill = Pill::default();
    pill.apply(&In::PillShow, 0.0);
    pill.apply(&phase("final", Some("")), 0.5);
    pill.tick(5.0);
    assert_eq!(pill.label(), "Aucun texte reconnu");
}

#[test]
fn config_sets_the_width() {
    let mut pill = Pill::default();
    assert_eq!(pill.width, 380.0);
    pill.apply(&In::PillConfig { width: 260.0 }, 0.0);
    assert_eq!(pill.width, 260.0);
}
