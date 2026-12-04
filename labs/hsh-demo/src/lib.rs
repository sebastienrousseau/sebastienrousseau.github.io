//! In-browser companion to the `hsh` crate — wraps the same algorithm
//! family (SHA-256, BLAKE3, Argon2id) for live interactive demos on the
//! hsh project page. The published `hsh` crate cannot yet be linked
//! against here because two of its transitive dependencies don't build
//! for `wasm32-unknown-unknown` (bcrypt's getrandom binding + argon2rs
//! age); the modern equivalents wrap the same algorithms with
//! wasm-friendly crates.

use argon2::{password_hash::PasswordHasher, Argon2};
use sha2::{Digest, Sha256};
use wasm_bindgen::prelude::*;

/// SHA-256 hex digest of an arbitrary UTF-8 string.
#[wasm_bindgen]
pub fn sha256_hex(input: &str) -> String {
    let mut hasher = Sha256::new();
    hasher.update(input.as_bytes());
    hex::encode(hasher.finalize())
}

/// BLAKE3 hex digest of an arbitrary UTF-8 string.
#[wasm_bindgen]
pub fn blake3_hex(input: &str) -> String {
    blake3::hash(input.as_bytes()).to_hex().to_string()
}

/// Argon2id password hash in PHC string format. argon2 generates the salt
/// from `getrandom`, which in the browser is `crypto.getRandomValues`
/// (the `wasm_js` feature).
#[wasm_bindgen]
pub fn argon2id_phc(password: &str) -> Result<String, JsValue> {
    Argon2::default()
        .hash_password(password.as_bytes())
        .map(|h| h.to_string())
        .map_err(|e| JsValue::from_str(&format!("{e}")))
}

#[cfg(test)]
mod tests {
    use super::*;
    use argon2::password_hash::{phc::PasswordHash, PasswordVerifier};

    #[test]
    fn digests_match_known_vectors() {
        assert_eq!(
            sha256_hex("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
        assert_eq!(
            blake3_hex("abc"),
            "6437b3ac38465133ffb63b75273a8db548c558465d79db03fd359c6cd5bd9d85"
        );
    }

    #[test]
    fn argon2id_phc_is_a_salted_verifiable_argon2id_hash() {
        let a = argon2id_phc("correct horse").unwrap();
        let b = argon2id_phc("correct horse").unwrap();
        assert!(a.starts_with("$argon2id$v=19$"), "{a}");
        assert_ne!(a, b, "each hash gets a fresh salt");
        let parsed = PasswordHash::new(&a).unwrap();
        assert!(Argon2::default()
            .verify_password(b"correct horse", &parsed)
            .is_ok());
        assert!(Argon2::default()
            .verify_password(b"wrong", &parsed)
            .is_err());
    }
}
