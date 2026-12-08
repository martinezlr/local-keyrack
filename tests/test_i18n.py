from local_keyrack.i18n import TEXTS, translate


def test_spanish_and_english_have_the_same_translation_keys():
    assert set(TEXTS["es"]) == set(TEXTS["en"])


def test_no_translation_is_exposed_as_an_internal_key():
    for language, translations in TEXTS.items():
        for key, value in translations.items():
            assert isinstance(value, str)
            assert value.strip()
            assert value != key


def test_password_settings_are_translated():
    assert translate("es", "change_master_password") == (
        "Cambiar contraseña maestra"
    )

    assert translate("en", "change_master_password") == (
        "Change master password"
    )