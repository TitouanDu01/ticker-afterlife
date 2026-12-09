# Ticker reuse: when is a released ticker taken by another company?
#
# Input : releases.csv (one row per released ticker, made by make_dataset.py from the
#         Ticker Afterlife identity table).
# Output: figures/*.png and results_R.csv in this folder.
#
# Models: Kaplan-Meier curves, a Cox model and a random survival forest (randomForestSRC).
# Time split: train on releases of 2004-2015, test on releases of 2016 and later.
# Benchmarks: symbol length only, and a placebo with the outcome shuffled inside each year.
#
#   Rscript research/ticker_reuse/reuse_analysis.R

suppressPackageStartupMessages({
  library(survival)
  library(randomForestSRC)
  library(ggplot2)
})
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
set.seed(7)

args <- commandArgs(trailingOnly = FALSE)
here <- dirname(normalizePath(sub("^--file=", "", args[grep("^--file=", args)])))
dir.create(file.path(here, "figures"), showWarnings = FALSE)

r <- read.csv(file.path(here, "releases.csv"), stringsAsFactors = FALSE)
r$reused <- as.integer(r$reused == "True" | r$reused == "TRUE" | r$reused == 1)
r$is_word <- as.integer(r$is_word == "True" | r$is_word == "TRUE" | r$is_word == 1)
r$length_group <- factor(ifelse(r$length <= 2, "1-2", as.character(r$length)), levels = c("4", "1-2", "3", "5"))
r$holder_kind <- relevel(factor(r$holder_kind), ref = "operating_company")
r$holder_nyse <- as.integer(r$holder_exchange %in% c("NYSE", "NYSE American", "NYSE Arca"))
r$ticker_change <- as.integer(r$end_reason == "ticker_change")
r$log_holder_years <- log1p(pmax(r$holder_years, 0))
r$prior_holders <- pmin(r$n_prior_holders, 3)
r$year <- (r$release_year - 2004) / 10
r$years <- r$days / 365.25
# new variables (17 Nov 2026): average gap between this ticker's past reuses, and how many
# used tickers of the same length were free at the end of the year before the release
r$has_prior_gap <- as.integer(!is.na(r$mean_prior_gap_years))
r$log_prior_gap <- log1p(ifelse(is.na(r$mean_prior_gap_years), 0, r$mean_prior_gap_years))
r$log_free_same_length <- log1p(r$free_same_length)

train <- r[r$release_year < 2016, ]
test <- r[r$release_year >= 2016, ]
cat(sprintf("releases %d (train %d, test %d); reused %.1f %%\n", nrow(r), nrow(train), nrow(test), 100 * mean(r$reused)))

# ---- Kaplan-Meier: share reused over time -------------------------------------------
km_plot <- function(var, label, file) {
  fit <- survfit(as.formula(paste("Surv(years, reused) ~", var)), data = r)
  d <- data.frame(time = fit$time, reused = 1 - fit$surv,
                  group = rep(sub(".*=", "", names(fit$strata)), fit$strata))
  g <- ggplot(d, aes(time, reused, colour = group)) + geom_step(linewidth = 0.8) +
    scale_y_continuous(labels = scales::percent) + coord_cartesian(xlim = c(0, 15)) +
    labs(x = "Years after the release", y = "Share taken by another company", colour = label) +
    theme_minimal(base_size = 12)
  ggsave(file.path(here, "figures", file), g, width = 7, height = 4.5, dpi = 150)
}
km_plot("length_group", "Letters", "km_length.png")
km_plot("is_word", "English word", "km_word.png")
km_plot("holder_kind", "Last holder", "km_holder.png")

# ---- Cox model --------------------------------------------------------------------
form <- Surv(years, reused) ~ length_group + is_word + zipf + vowel_share + holder_kind + holder_nyse +
  log_holder_years + prior_holders + ticker_change + year
cox_base <- coxph(form, data = train)
c_cox_base <- concordance(cox_base, newdata = test)$concordance
form <- update(form, . ~ . + has_prior_gap + log_prior_gap + log_free_same_length)
cox <- coxph(form, data = train)
c_cox <- concordance(cox, newdata = test)$concordance
cox_len <- coxph(Surv(years, reused) ~ length_group, data = train)
c_len <- concordance(cox_len, newdata = test)$concordance

# ---- Random survival forest -------------------------------------------------------
vars_base <- c("length", "is_word", "zipf", "vowel_share", "holder_kind", "holder_nyse", "log_holder_years",
               "prior_holders", "ticker_change", "year")
rsf_base <- rfsrc(Surv(years, reused) ~ ., data = train[, c("years", "reused", vars_base)],
                  ntree = 300, nodesize = 20, seed = -7)
c_rsf_base <- concordance(Surv(test$years, test$reused) ~ predict(rsf_base, newdata = test[, vars_base])$predicted,
                          reverse = TRUE)$concordance
vars <- c(vars_base, "has_prior_gap", "log_prior_gap", "log_free_same_length")
rsf <- rfsrc(Surv(years, reused) ~ ., data = train[, c("years", "reused", vars)],
             ntree = 300, nodesize = 20, importance = TRUE, seed = -7)
risk <- predict(rsf, newdata = test[, vars])$predicted
c_rsf <- concordance(Surv(test$years, test$reused) ~ risk, reverse = TRUE)$concordance

# ---- Placebo: outcome shuffled inside each release year ---------------------------
shuffled <- r
for (y in unique(r$release_year)) {
  i <- which(r$release_year == y)
  k <- sample(i)
  shuffled[i, c("years", "reused")] <- r[k, c("years", "reused")]
}
cox_p <- coxph(form, data = shuffled[shuffled$release_year < 2016, ])
c_placebo <- concordance(cox_p, newdata = shuffled[shuffled$release_year >= 2016, ])$concordance

res <- data.frame(model = c("placebo", "length only (Cox)", "Cox, first variables", "Cox, with new variables",
                            "random survival forest, first variables", "random survival forest, with new variables"),
                  c_index_test = round(c(c_placebo, c_len, c_cox_base, c_cox, c_rsf_base, c_rsf), 3))
print(res)
write.csv(res, file.path(here, "results_R.csv"), row.names = FALSE)

hr <- data.frame(term = names(coef(cox)), hazard_ratio = round(exp(coef(cox)), 2),
                 p = signif(summary(cox)$coefficients[, "Pr(>|z|)"], 2))
print(hr)
write.csv(hr, file.path(here, "cox_hazard_ratios.csv"), row.names = FALSE)

imp <- sort(rsf$importance, decreasing = TRUE)
vi <- data.frame(variable = factor(names(imp), levels = rev(names(imp))), importance = as.numeric(imp))
g <- ggplot(vi, aes(importance, variable)) + geom_col(fill = "steelblue") +
  labs(x = "Permutation importance (random survival forest)", y = NULL) + theme_minimal(base_size = 12)
ggsave(file.path(here, "figures", "rsf_importance.png"), g, width = 7, height = 4.5, dpi = 150)
print(vi)
