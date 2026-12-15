test_that("calculate_mma_elo conserves rating sum and rewards finishes", {
  fights <- tibble::tibble(
    fighter_a = c("Makhachev", "Makhachev", "Volkanovski"),
    fighter_b = c("Oliveira", "Poirier", "Holloway"),
    result_a = c(1, 1, 1),
    method = c("SUB", "SUB", "DEC")
  )
  out <- calculate_mma_elo(fights)
  expect_equal(nrow(out), 5L)
  expect_equal(sum(out$elo), 5 * 1500, tolerance = 1e-6)
  expect_true(out$elo[out$fighter == "Makhachev"] > out$elo[out$fighter == "Volkanovski"])
})
