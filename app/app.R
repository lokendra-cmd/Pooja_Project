# Primary entry for Posit Connect Cloud / local shiny::runApp("app")
# global.R is loaded automatically before this file.

source("ui.R", local = TRUE)
source("server.R", local = TRUE)

shinyApp(ui = ui, server = server)
