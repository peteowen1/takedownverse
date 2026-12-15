#' Load 32-Year MMA Computer-Vision Bout Summary Table
#'
#' @param years Optional integer vector of years to filter.
#' @param divisions Optional character vector of weight divisions to filter.
#' @param qa_only Logical; if TRUE keep `gd_qa_pass == TRUE` broadcasts only.
#' @param data_dir Optional local directory containing `cv_bouts.parquet`.
#' @return A tibble of bout-level MMA biomechanics and semantic tags.
#' @export
load_cv_bouts <- function(years = NULL, divisions = NULL, qa_only = FALSE, data_dir = NULL) {
  df <- .read_takedown_parquet("cv_bouts.parquet", data_dir = data_dir)
  if (!is.null(years) && "year" %in% names(df)) {
    df <- dplyr::filter(df, .data$year %in% years)
  }
  if (!is.null(divisions) && "division" %in% names(df)) {
    df <- dplyr::filter(df, tolower(.data$division) %in% tolower(divisions))
  }
  if (isTRUE(qa_only) && "gd_qa_pass" %in% names(df)) {
    df <- dplyr::filter(df, as.logical(.data$gd_qa_pass))
  }
  df
}

#' Load 5-Minute Round-Level MMA Computer-Vision Segments
#'
#' @param bout_ids Optional character vector of `bout_id` values to filter.
#' @param data_dir Optional local directory containing `cv_segments.parquet`.
#' @return A tibble of segment-level MMA biomechanics.
#' @export
load_cv_segments <- function(bout_ids = NULL, data_dir = NULL) {
  df <- .read_takedown_parquet("cv_segments.parquet", data_dir = data_dir)
  if (!is.null(bout_ids) && "bout_id" %in% names(df)) {
    df <- dplyr::filter(df, .data$bout_id %in% bout_ids)
  }
  df
}

#' Aggregate Career MMA Biomechanical Fingerprints by Fighter
#'
#' @param bouts Data frame returned by [load_cv_bouts()].
#' @param min_bouts Minimum number of filmed bouts required.
#' @return A tibble summarizing ground share, clinch share, standing share, and level-change tempo.
#' @export
load_fighter_cv_profiles <- function(bouts = NULL, min_bouts = 2L) {
  if (is.null(bouts)) bouts <- load_cv_bouts()
  side_a <- dplyr::transmute(
    bouts,
    fighter = as.character(.data$fighter_a),
    year = .data$year,
    pct_ground = .data$pct_ground_fight,
    pct_clinch = .data$pct_clinch_cage,
    pct_standing = .data$pct_standing_strike,
    level_changes = .data$level_changes_per_rd
  )
  side_b <- dplyr::transmute(
    bouts,
    fighter = as.character(.data$fighter_b),
    year = .data$year,
    pct_ground = .data$pct_ground_fight,
    pct_clinch = .data$pct_clinch_cage,
    pct_standing = .data$pct_standing_strike,
    level_changes = .data$level_changes_per_rd
  )
  dplyr::bind_rows(side_a, side_b) |>
    dplyr::filter(!is.na(.data$fighter), nzchar(trimws(.data$fighter))) |>
    dplyr::group_by(.data$fighter) |>
    dplyr::summarise(
      n_bouts = dplyr::n(),
      first_year = min(.data$year, na.rm = TRUE),
      last_year = max(.data$year, na.rm = TRUE),
      mean_pct_ground = mean(.data$pct_ground, na.rm = TRUE),
      mean_pct_clinch = mean(.data$pct_clinch, na.rm = TRUE),
      mean_pct_standing = mean(.data$pct_standing, na.rm = TRUE),
      mean_level_changes = mean(.data$level_changes, na.rm = TRUE),
      .groups = "drop"
    ) |>
    dplyr::filter(.data$n_bouts >= min_bouts) |>
    dplyr::arrange(dplyr::desc(.data$n_bouts), .data$fighter)
}
