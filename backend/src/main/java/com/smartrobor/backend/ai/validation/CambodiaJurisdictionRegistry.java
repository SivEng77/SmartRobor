package com.smartrobor.backend.ai.validation;

import com.smartrobor.backend.common.exception.BadRequestException;
import java.text.Normalizer;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

/**
 * Mirrors the 25 supported Cambodian jurisdictions and official Khmer/English aliases defined in
 * machine_learning/src/v7_5/profiling.py (SUPPORTED_PROVINCES and _PROVINCE_ALIASES) so invalid or
 * oversized province names are rejected locally before calling FastAPI without truncating or inventing names.
 */
public final class CambodiaJurisdictionRegistry {

    // Matches FastAPI UserProfileV75.province Field(max_length=80).
    public static final int MAX_PROVINCE_LENGTH = 80;

    private static final Map<String, String> ALIAS_TO_CANONICAL = buildAliasMap();

    private CambodiaJurisdictionRegistry() {
    }

    /**
     * Validates that the project province satisfies FastAPI UserProfileV75 length and Cambodian
     * jurisdiction rules, returning the canonical Cambodian province name.
     */
    public static String validateAndResolveCanonical(String rawProvince) {
        if (rawProvince == null || rawProvince.trim().isEmpty()) {
            throw new BadRequestException("Project province is required before generating AI business ideas");
        }
        String trimmed = rawProvince.trim();
        if (trimmed.length() > MAX_PROVINCE_LENGTH) {
            throw new BadRequestException(
                    "Project province exceeds AI service maximum length of " + MAX_PROVINCE_LENGTH + " characters"
            );
        }
        return resolveCanonical(trimmed)
                .orElseThrow(() -> new BadRequestException(
                        "Unsupported Cambodian province for AI generation: '" + trimmed + "'"
                ));
    }

    /**
     * Resolves an English, Khmer, or official alias province name to its canonical Cambodian name.
     */
    public static Optional<String> resolveCanonical(String rawProvince) {
        if (rawProvince == null || rawProvince.isBlank()) {
            return Optional.empty();
        }
        String normalized = normalizeText(rawProvince);
        if (normalized.isEmpty()) {
            return Optional.empty();
        }
        return Optional.ofNullable(ALIAS_TO_CANONICAL.get(normalized));
    }

    /**
     * Matches machine_learning/src/v6_5/data.py normalize(): NFKC, strip zero-width spaces,
     * lowercase, and collapse internal whitespace.
     */
    public static String normalizeText(String raw) {
        if (raw == null) {
            return "";
        }
        String nfkc = Normalizer.normalize(raw, Normalizer.Form.NFKC)
                .replace("\u200b", "")
                .toLowerCase(Locale.ROOT)
                .trim();
        return nfkc.replaceAll("\\s+", " ");
    }

    private static Map<String, String> buildAliasMap() {
        Map<String, String> map = new LinkedHashMap<>();
        register(map, "Phnom Penh", "phnom penh", "pp", "ភ្នំពេញ", "រាជធានីភ្នំពេញ");
        register(map, "Battambang", "battambang", "បាត់ដំបង");
        register(map, "Siem Reap", "siem reap", "siemreap", "សៀមរាប");
        register(map, "Preah Sihanouk", "preah sihanouk", "sihanoukville", "ព្រះសីហនុ", "កំពង់សោម");
        register(map, "Kampot", "kampot", "កំពត");
        register(map, "Kandal", "kandal", "កណ្ដាល", "កណ្តាល");
        register(map, "Kampong Cham", "kampong cham", "កំពង់ចាម");
        register(map, "Takeo", "takeo", "តាកែវ");
        register(map, "Banteay Meanchey", "banteay meanchey", "បន្ទាយមានជ័យ");
        register(map, "Kampong Speu", "kampong speu", "កំពង់ស្ពឺ");
        register(map, "Kampong Thom", "kampong thom", "កំពង់ធំ");
        register(map, "Kampong Chhnang", "kampong chhnang", "កំពង់ឆ្នាំង");
        register(map, "Prey Veng", "prey veng", "ព្រៃវែង");
        register(map, "Svay Rieng", "svay rieng", "ស្វាយរៀង");
        register(map, "Pursat", "pursat", "ពោធិ៍សាត់");
        register(map, "Kratie", "kratie", "ក្រចេះ");
        register(map, "Koh Kong", "koh kong", "កោះកុង");
        register(map, "Kep", "kep", "កែប");
        register(map, "Pailin", "pailin", "ប៉ៃលិន");
        register(map, "Preah Vihear", "preah vihear", "ព្រះវិហារ");
        register(map, "Stung Treng", "stung treng", "ស្ទឹងត្រែង");
        register(map, "Ratanak Kiri", "ratanak kiri", "ratanakiri", "រតនគិរី");
        register(map, "Mondul Kiri", "mondul kiri", "mondulkiri", "មណ្ឌលគិរី");
        register(map, "Oddar Meanchey", "oddar meanchey", "ឧត្តរមានជ័យ");
        register(map, "Tboung Khmum", "tboung khmum", "ត្បូងឃ្មុំ");
        return Map.copyOf(map);
    }

    private static void register(Map<String, String> map, String canonical, String... aliases) {
        map.put(normalizeText(canonical), canonical);
        for (String alias : aliases) {
            map.put(normalizeText(alias), canonical);
        }
    }
}
