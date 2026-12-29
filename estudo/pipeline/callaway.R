# Callaway e Sant'Anna com controles ainda não tratados. Entrada: painel balanceado (id, repo, g, t, desfechos).
suppressMessages(library(did))
a <- commandArgs(trailingOnly = TRUE)
d <- read.csv(a[1]); saida <- a[2]
# "variavel": período de referência variável (padrão do did), como sensibilidade
variavel <- length(a) > 2 && a[3] == "variavel"
base <- if (variavel) "varying" else "universal"
sufixo <- if (variavel) "_variavel" else ""
desfechos <- setdiff(names(d), c("id", "repo", "g", "t"))
din <- list(); geral <- list()
for (y in desfechos) {
  x <- d[, c("id", "g", "t", y)]
  completos <- names(which(tapply(!is.na(x[[y]]), x$id, all)))   # projetos sem mês faltante no desfecho
  x <- x[x$id %in% completos, ]
  set.seed(42)
  m <- att_gt(yname = y, tname = "t", idname = "id", gname = "g", data = x, control_group = "notyettreated",
              base_period = base, bstrap = TRUE, biters = 1000, cband = TRUE, clustervars = "id")
  e <- aggte(m, type = "dynamic", na.rm = TRUE)
  g <- aggte(m, type = "group", na.rm = TRUE)
  trat <- unique(x[, c("id", "g")])
  ultimo <- max(x$g)
  din[[y]] <- data.frame(desfecho = y, e = e$egt, att = e$att.egt, se = e$se.egt, critico = e$crit.val.egt,
                         tratados = sapply(e$egt, function(k) sum(trat$g < ultimo & trat$g + k < ultimo &
                                                                  trat$g + k >= min(x$t))),
                         projetos = length(completos))
  geral[[y]] <- data.frame(desfecho = y, att = g$overall.att, se = g$overall.se, projetos = length(completos),
                           media_antes = mean(x[[y]][x$t == x$g - 1]))
}
write.csv(do.call(rbind, din), file.path(saida, paste0("cs_dinamico", sufixo, ".csv")), row.names = FALSE)
write.csv(do.call(rbind, geral), file.path(saida, paste0("cs_geral", sufixo, ".csv")), row.names = FALSE)

# Diagnóstico: influência de cada projeto (tira um de cada vez), sem bootstrap.
if (length(a) > 2 && a[3] == "influencia") {
  res <- list()
  for (y in desfechos) {
    for (fora in c(0, unique(d$id))) {
      x <- d[d$id != fora, c("id", "g", "t", y)]
      completos <- names(which(tapply(!is.na(x[[y]]), x$id, all)))
      x <- x[x$id %in% completos, ]
      m <- suppressWarnings(att_gt(yname = y, tname = "t", idname = "id", gname = "g", data = x,
                                   control_group = "notyettreated", base_period = "universal", bstrap = FALSE,
                                   cband = FALSE))
      att <- suppressWarnings(aggte(m, type = "group", na.rm = TRUE))$overall.att
      res[[length(res) + 1]] <- data.frame(desfecho = y, sem_projeto = if (fora == 0) "" else d$repo[d$id == fora][1],
                                           att = att)
    }
  }
  write.csv(do.call(rbind, res), file.path(saida, "cs_influencia.csv"), row.names = FALSE)
}
