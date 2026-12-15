#' Sequential MMA Elo Rating System with Finish-Method Multiplier
#'
#' Computes chronological fighter Elo ratings from a fight ledger with columns
#' `fighter_a`, `fighter_b`, `result_a` (1 = A win, 0.5 = draw, 0 = B win),
#' and optional `method` (`"KO"`, `"TKO"`, `"SUB"`, `"DEC"`).
#'
#' @param fights Chronological data frame of MMA fights.
#' @param k Base K-factor (default 36).
#' @param finish_mult Multiplier applied on KO/TKO/SUB finishes (default 1.25).
#' @param init_elo Starting rating for debut fighters (default 1500).
#' @return A tibble of final fighter ratings sorted descending.
#' @export
calculate_mma_elo <- function(fights, k = 36, finish_mult = 1.25, init_elo = 1500) {
  req <- c("fighter_a", "fighter_b", "result_a")
  missing_cols <- setdiff(req, names(fights))
  if (length(missing_cols) > 0) {
    cli::cli_abort("Missing required columns: {.val {missing_cols}}")
  }
  ratings <- new.env(hash = TRUE, parent = emptyenv())
  counts <- new.env(hash = TRUE, parent = emptyenv())
  has_method <- "method" %in% names(fights)

  get_r <- function(f) if (exists(f, envir = ratings, inherits = FALSE)) get(f, envir = ratings, inherits = FALSE) else init_elo
  inc_n <- function(f) {
    cur <- if (exists(f, envir = counts, inherits = FALSE)) get(f, envir = counts, inherits = FALSE) else 0L
    assign(f, cur + 1L, envir = counts)
  }

  for (i in seq_len(nrow(fights))) {
    fa <- as.character(fights$fighter_a[[i]])
    fb <- as.character(fights$fighter_b[[i]])
    sa <- as.numeric(fights$result_a[[i]])
    ra <- get_r(fa)
    rb <- get_r(fb)
    ea <- 1 / (1 + 10^((rb - ra) / 400))
    is_fin <- has_method && grepl("KO|SUB", toupper(as.character(fights$method[[i]]))) && sa != 0.5
    k_eff <- if (is_fin) k * finish_mult else k
    assign(fa, ra + k_eff * (sa - ea), envir = ratings)
    assign(fb, rb + k_eff * ((1 - sa) - (1 - ea)), envir = ratings)
    inc_n(fa)
    inc_n(fb)
  }

  fighters <- ls(ratings)
  tibble::tibble(
    fighter = fighters,
    elo = vapply(fighters, function(f) get(f, envir = ratings, inherits = FALSE), numeric(1)),
    fights = vapply(fighters, function(f) get(f, envir = counts, inherits = FALSE), integer(1))
  ) |>
    dplyr::arrange(dplyr::desc(.data$elo))
}
