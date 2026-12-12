# Chart type catalogue — ppt_design

The inventory of chart forms available to the exhibit rules in `SKILL.md`. When the form test in Choosing the exhibit selects a chart, the comparison classification names the data relationship, and the group below for that relationship is the menu the form is chosen from. A form outside this catalogue is a new catalogue entry first, added with the same fields as the entries here, never an improvisation at build time.

Entries are grouped by the data relationship the slide answers. Groups map to the skill's five comparison classes where they reach (component, item, time series, frequency distribution, correlation) and to the FT Visual Vocabulary relationships for the rest (deviation, distribution, spatial, flow, magnitude). Each entry names the data shape it serves, the relationship it answers, the condition under which it beats a table or the plainer form, and its standing caution. Library names are noted where they differ from the canonical name or where a library lacks the form and approximates it; a cosmetic variant of a canonical type is carried in that type's entry as a variant, not as its own entry. Library notes refer to MS Office, matplotlib, and recharts.

## Change over time

### Line chart

- Data: one or more quantitative series over an ordered, evenly spaced axis, usually time.
- Answers: time series (FT change over time).
- Beats a table when the reader's task is the trend, the turning points, or the exception, not any single value.
- Libraries: Office Line (with markers variant), matplotlib `plot`, recharts LineChart.
- Caution: connecting points across uneven intervals or missing periods asserts a continuity the data does not have. Interpolate nothing silently.

### Step chart

- Data: a quantitative value that changes at discrete moments and holds between them, over time or an ordered axis.
- Answers: time series, where the value is a state, not a measurement.
- Beats a line chart when the underlying quantity is piecewise constant, such as a price, a rate, or a headcount, because the line's slopes invent gradual change.
- Libraries: matplotlib `step` and `stairs`, recharts Line with step interpolation. Office has no native step form and approximates it with a line chart, which loses the distinction.
- Caution: none standing beyond the line chart's.

### Area chart

- Data: one quantitative series over time where cumulative magnitude matters, or a few series whose total matters.
- Answers: time series (FT change over time, magnitude).
- Beats a line chart when the volume under the curve is itself the message, such as total throughput or cumulative exposure.
- Libraries: Office Area, matplotlib `fill_between`, recharts AreaChart. Variants: stacked area and 100 percent stacked area, which route to the component group below when composition is the claim.
- Caution: overlapping unstacked areas hide every series but the front one. Two or more series that must each be read go stacked, in small multiples, or back to lines.

### Slope chart

- Data: values for a set of items at exactly two (rarely three) time points.
- Answers: time series reduced to direction and rank change (FT change over time, ranking).
- Beats a table when the story is who rose, who fell, and who overtook whom between the two points, because the crossings carry it faster than paired columns.
- Libraries: no native form in Office or recharts. matplotlib builds it from `plot` over two x positions.
- Caution: honest only for two points. A third point turns it into a line chart with most of the path hidden.

### Bump chart

- Data: ranks of a set of items across several ordered periods, ranks only, no magnitudes.
- Answers: time series of rank (FT ranking, change over time).
- Beats a table when the claim is movement in standing over time and the size of the gaps between ranks does not matter.
- Libraries: no native form in any of the three. matplotlib builds it from `plot` on inverted rank axes.
- Caution: it discards magnitude entirely. A rank swap between near-equal values reads as drama the data does not support.

### Streamgraph

- Data: many quantitative series over time, read as the shifting shape of the whole, not as individual values.
- Answers: time series composition (FT change over time, part-to-whole).
- Beats a stacked area chart when there are too many series for any baseline reading and the claim is the pattern of the mix, not any series' value.
- Libraries: matplotlib `stackplot` with a displaced (wiggle) baseline. Office and recharts have no native form.
- Caution: no series but the bottom one has a readable baseline, so no value can be read off it. If a value must be read, this is the wrong form.

### Sparkline

- Data: one short quantitative series, presented at word size inside text, a table cell, or a stat block.
- Answers: time series, as context rather than as the exhibit.
- Beats a table when the number beside it needs its recent shape, and a full chart would promote a supporting fact into the slide's exhibit.
- Libraries: Office worksheet sparklines (line, column, and win-loss variants), matplotlib as a miniature axes, recharts as a small AreaChart or LineChart without axes.
- Caution: it carries no axis, so it shows shape only. Never let it stand as evidence for a magnitude claim.

### Candlestick and OHLC chart

- Data: open, high, low, and close values per period, in that structure.
- Answers: time series of a traded or ranged quantity (FT change over time, deviation).
- Beats a table when the reader must see period volatility and direction together across many periods.
- Libraries: Office Stock family (high-low-close, open-high-low-close, and volume variants), recharts has no native form. matplotlib core has no candlestick, and the form is approximated with custom patches or the mplfinance extension.
- Caution: it is legible only to audiences who already read it. For a general audience, a line for the close plus a range band for the spread states the same facts plainly.

### Calendar heatmap

- Data: one quantitative value per day across months or years.
- Answers: time series at daily grain (FT change over time, distribution).
- Beats a table when the claim is a weekly, seasonal, or weekday pattern across a long span, which no line chart shows as directly.
- Libraries: no native form in any of the three. matplotlib builds it from `imshow` or `pcolormesh` over a week-by-month grid. Office approximates it with a conditionally formatted table, which is the table wearing the form.
- Caution: the color dimension carries magnitude only. Exact values still belong in labels or a table beside it.

### Timeline bars (Gantt)

- Data: named tasks or phases, each with a start and an end on a time axis.
- Answers: time series of spans rather than points (FT change over time).
- Beats a table when overlap, sequence, and idle gaps between phases are the point, because a start-and-end table hides all three.
- Libraries: matplotlib `broken_barh`. Office approximates it with a stacked bar whose first series is made invisible. recharts has no native form.
- Caution: it is a schedule diagram wearing chart form. Durations read as lengths, so the time axis must be true and shared, never broken to fit.

## Magnitude and ranking

### Column chart

- Data: one quantitative value per category, categories few and labels short.
- Answers: item comparison (FT magnitude, ranking).
- Beats a table when the reader compares values across the set rather than looking any one up, and beats a bar chart when category labels are short or the categories are time periods.
- Libraries: Office Column (clustered variant, with stacked variants routing to the component group), matplotlib `bar`, recharts BarChart.
- Caution: bars start at zero, without exception. A truncated axis on a length encoding is the standing chart lie.

### Bar chart

- Data: one quantitative value per category, categories many or labels long.
- Answers: item comparison (FT magnitude, ranking).
- Beats a column chart when labels need the horizontal room or the set runs past about seven categories, and beats a table when the ranking itself is the claim.
- Libraries: Office Bar, matplotlib `barh`, recharts BarChart with vertical layout.
- Caution: sort by value unless the categories carry a natural order. An unsorted ranking chart makes the reader do the chart's job.

### Lollipop chart

- Data: one quantitative value per category, many categories, values read approximately.
- Answers: item comparison (FT magnitude, ranking).
- Beats a bar chart when the set is large and the bars' ink would dominate the slide, because the thin stem and dot keep the comparison while dropping the weight.
- Libraries: matplotlib `stem` with markers, or `scatter` over `hlines`. Office and recharts approximate it with a scatter and drop lines combination.
- Caution: the dot is a position judgement, weaker than the bar's length. When two values are close and the difference matters, use bars.

### Dot plot

- Data: one or two quantitative values per category on a single common scale, often before-and-after or plan-and-actual pairs.
- Answers: item comparison and deviation (FT magnitude, deviation).
- Beats a grouped bar chart when the gap between the paired values is the story, because the eye reads the gap directly instead of comparing four bar tops.
- Libraries: matplotlib `scatter` on a categorical axis. Office approximates it with a scatter chart over category positions. recharts approximates it inside ScatterChart.
- Caution: with more than two values per category the pairs tangle. Split or return to grouped bars.

### Bullet chart

- Data: one quantitative value per item, each with a target and qualitative ranges (poor, satisfactory, good) behind it.
- Answers: item comparison against a standard (FT magnitude, deviation). Few's form, designed as the dashboard alternative to the gauge.
- Beats a table when many measures must each be judged against their target at a glance, and beats a gauge everywhere, because it carries the same judgement in a fraction of the space and stacks into a list.
- Libraries: no native form in any of the three. matplotlib builds it from layered `barh`. Office approximates it with a stacked bar over a marker. recharts approximates it inside ComposedChart.
- Caution: the background ranges must be the real performance bands, stated in the source line. Invented bands make the verdict decorative.

### Radial bar chart

- Data: one quantitative value per category, usually progress of each item toward a common maximum.
- Answers: item comparison in circular form (FT magnitude).
- Beats a bar chart only when the form's job is progress toward a full ring per item and the audience reads completion, not precise value.
- Libraries: recharts RadialBarChart, matplotlib `bar` on polar axes. Office approximates it with a doughnut, which loses the per-item scale.
- Caution: arc length and area judgements are weak channels under the skill's encoding order. For any precise comparison, bars win. A decorative ring with no stated maximum is not this form, it is ornament.

## Part-to-whole and composition

### Pie and doughnut chart

- Data: a few category shares of one meaningful total.
- Answers: component (FT part-to-whole).
- Beats a table only when the claim is one dominant share or a rough split felt at a glance, with two to about five slices. Past that, a sorted bar chart beats both.
- Libraries: Office Pie and Doughnut (the doughnut variant carries several series as rings), matplotlib `pie`, recharts PieChart. Half-doughnut and parliament (seat-share) forms are variants of the doughnut.
- Caution: angle and area are low in the measured accuracy order, so slices of similar size cannot be ranked by eye. Label every slice with its value, and never use the form in 3D, where perspective inflates the front slices.

### Stacked bar and column

- Data: category totals, each split into the same component parts.
- Answers: component across categories (FT part-to-whole, magnitude).
- Beats a table when both the totals and the rough composition matter at once. The 100 percent stacked variant, which normalizes every total to the same length, beats it when only the composition matters and the totals do not.
- Libraries: Office stacked and 100 percent stacked Column and Bar, matplotlib stacked `bar`, recharts BarChart with a shared stack id.
- Caution: only the bottom segment and the total share a baseline. A middle segment can be compared across categories only roughly, so a claim about one middle segment needs its own chart.

### Marimekko chart

- Data: a two-way composition where both the category totals and the shares inside them vary and both matter.
- Answers: component with magnitude (FT part-to-whole, magnitude).
- Beats a stacked bar when the column widths (the totals) carry information the reader must also judge, because the stacked bar throws the totals' relative size into a single length each while the marimekko makes width a second read.
- Libraries: no native form in any of the three. matplotlib builds it from `bar` with per-column widths. Also called a mosaic chart.
- Caution: area judgements are weak, and two encodings at once is the most a slide chart should ask. If either the totals or the shares are secondary, the simpler stacked bar wins.

### Ternary plot

- Data: three components per observation, constrained to sum to a constant, usually 100 percent.
- Answers: component in three variables at once (FT part-to-whole, correlation).
- Beats a table when the claim is where observations cluster in the three-way mix, near a corner, an edge, or the center, because no set of pairwise charts shows the joint position.
- Libraries: no native form in any of the three. matplotlib builds it through the python-ternary extension on a triangular axis. Office and recharts have no form.
- Caution: the triangular axes take teaching. Label all three corners and the reading direction on the chart, and reserve the form for audiences and appendixes where a three-way mix is a working concept.

### Treemap

- Data: a hierarchy of parts, sized by one quantitative value, two levels comfortably, three at most.
- Answers: component over a hierarchy (FT part-to-whole).
- Beats a table when the hierarchy has many small parts whose relative weight must be seen at once, such as a budget by department and team, where a pie fails past a handful of slices.
- Libraries: Office Treemap, recharts Treemap. matplotlib has no native form, and the squarify extension approximates it.
- Caution: small rectangles cannot carry labels, so the tail of the hierarchy is present but unreadable. State in the source line or a companion table what the unlabelled tail holds.

### Sunburst chart

- Data: a hierarchy of parts, sized by one quantitative value, read level by level from the center out.
- Answers: component over a hierarchy (FT part-to-whole).
- Beats a treemap when the claim is about the levels themselves, the share of each branch at each depth, rather than the leaf sizes.
- Libraries: Office Sunburst, recharts SunburstChart. matplotlib has no native form. The icicle chart is this form unrolled onto straight axes and reads more precisely, and libraries approximate it with stacked bars.
- Caution: outer rings divide the same angle into ever thinner slices, so leaf shares past two levels cannot be compared. If leaves must be compared, use the treemap or a table.

### Waffle chart

- Data: shares of one total, expressed as a grid of equal cells, usually ten by ten.
- Answers: component (FT part-to-whole).
- Beats a pie when the audience must feel the proportion as a count, because cells are counted rather than angles judged.
- Libraries: no native form in any of the three. matplotlib builds it from a scatter or image grid. Office approximates it with a filled cell table.
- Caution: the grid's resolution is the precision. A 100-cell waffle cannot show a share finer than one percent, and must not be labelled as if it could.

### Unit chart (icon array)

- Data: a count out of a stated whole, one mark per unit or per stated group of units.
- Answers: component as frequency (FT part-to-whole, magnitude).
- Beats a percentage, and any chart, when the audience must feel how often something happens, stated in natural frequencies such as 10 out of 1,000. This is the form the skill's exhibit rules already name for counts out of a whole.
- Libraries: no native form in any of the three. Built as a custom graphic or SVG in the deck workflow.
- Caution: the marks are counts, not decoration, so the icon-grid ban does not apply, but the array must be a true grid of counted units. A decorative row of icons is not this form.

## Distribution

### Histogram

- Data: many observations of one quantitative variable, grouped into bins.
- Answers: frequency distribution (FT distribution).
- Beats a table when the shape of the spread, its center, skew, gaps, and outliers, is the claim, because no column of numbers shows shape.
- Libraries: Office Histogram, matplotlib `hist`, recharts BarChart over binned data.
- Caution: bin width is an editorial choice that can manufacture or hide a mode. State the bin width in the source line, and never present binned bars with gaps between them as if they were categories.

### Box plot

- Data: the distribution of one quantitative variable for each of several groups, summarized as median, quartiles, and outliers.
- Answers: frequency distribution compared across groups (FT distribution).
- Beats a table when groups must be compared on center and spread together, and beats a bar chart of means because it refuses to hide the spread behind an average.
- Libraries: Office Box and Whisker, matplotlib `boxplot`, recharts has no native form and approximates it with a custom composed shape.
- Caution: the summary hides the shape inside the box, including a bimodal split. Where the shape itself is the claim, use the violin or a histogram per group.

### Violin plot

- Data: the full estimated density of one quantitative variable per group.
- Answers: frequency distribution compared across groups (FT distribution).
- Beats a box plot when the shape inside each group, especially bimodality, is part of the claim.
- Libraries: matplotlib `violinplot`. Office and recharts have no native form. The bean plot is a variant that adds the individual observations as ticks.
- Caution: the smooth density is an estimate, and its tails extend past the observed data. Audiences who do not know the form read the width as a count of something. Use it for analytical audiences.

### Strip plot and beeswarm

- Data: every observation of one quantitative variable per group, shown as individual marks.
- Answers: frequency distribution at observation grain (FT distribution).
- Beats a box plot or histogram when the count is small enough that each observation can stand, and the audience should see that the summary rests on few points.
- Libraries: matplotlib as jittered `scatter` (the beeswarm's non-overlapping layout comes from the seaborn extension). Office and recharts approximate it with a scatter over category positions.
- Caution: past a few hundred points the marks saturate and the form lies by density. Bin or summarize instead.

### Event plot and rug plot

- Data: the positions of events or observations along one axis, one tick per occurrence.
- Answers: frequency distribution as occurrence pattern (FT distribution).
- Beats a histogram when the exact positions matter more than the counts per bin, such as failures along a timeline or trials along a scale.
- Libraries: matplotlib `eventplot`, with the rug plot as the single-row variant along an axis edge. Office and recharts have no native form.
- Caution: it carries occurrence only, no magnitude. Pair it with the chart that carries the size of each event if size matters.

### Cumulative distribution (ECDF)

- Data: many observations of one quantitative variable, plotted as the share of observations at or below each value.
- Answers: frequency distribution read as percentiles (FT distribution).
- Beats a histogram when the claim is stated in percentiles, such as the value nine of ten cases fall under, because the ECDF reads percentiles directly off the axes with no binning choice.
- Libraries: matplotlib `ecdf`. Office approximates it with a line chart over sorted cumulative values. recharts approximates it in LineChart.
- Caution: it is unfamiliar to general audiences. Label the percentile reading explicitly on the chart, or the form fails its reader.

### Density curve

- Data: a smoothed estimate of one quantitative variable's distribution.
- Answers: frequency distribution (FT distribution).
- Beats a histogram when several distributions must be overlaid for comparison, because overlapping histograms occlude and overlapping density curves do not.
- Libraries: matplotlib core draws it from a computed estimate (the estimate itself comes from scipy or the seaborn extension). Office and recharts have no native form.
- Caution: the smoothing bandwidth is an editorial choice, like bin width, and the curve's area is the data, not its height at a point. Never let a reader read a peak height as a count.

### Pareto chart

- Data: category counts or costs, sorted descending, with the cumulative share of the total as a line.
- Answers: item ranking read as cumulative component (FT ranking, part-to-whole). Office files it under Histogram, but its claim is prioritization, not distribution shape.
- Beats a sorted bar chart when the decision is where the cumulative share crosses a threshold, such as the few causes that account for most defects, because the crossing is the exhibit.
- Libraries: Office Pareto, matplotlib as a bar and line combination, recharts inside ComposedChart.
- Caution: the cumulative line reads against a percentage scale derived from the same data and fixed from 0 to 100, so no second quantity is plotted and the scale cannot be stretched to manufacture a crossing. That fixed, derived scale is what separates this form from the dual-axis chart, and it is labelled as a percentage of the total. A variant plotting a second quantity against that scale is a dual-axis chart and carries that entry's bar on explanatory slides.

## Correlation and density

### Scatter plot

- Data: two quantitative variables, one mark per observation.
- Answers: correlation (FT correlation).
- Beats a table whenever the relationship's shape, direction, clustering, or outliers are the claim, because a table of pairs shows none of them.
- Libraries: Office XY (Scatter), matplotlib `scatter`, recharts ScatterChart.
- Caution: the form invites a causation reading the data may not support. The slide's title must state the association, not the cause, unless the design of the study earns the cause.

### Bubble chart

- Data: three quantitative variables, the third carried by mark area, often with a fourth by color.
- Answers: correlation with magnitude (FT correlation, magnitude).
- Beats a scatter plot when the third variable changes the reading of the relationship, such as weighting each point by population.
- Libraries: Office Bubble, matplotlib `scatter` with sized marks, recharts ScatterChart with a size axis.
- Caution: area is a weak channel, so the third variable reads as rough weight only. Scale areas, never radii, to the values, and say so in the source line.

### Connected scatter plot

- Data: two quantitative variables observed over time, joined in time order.
- Answers: correlation read as a path (FT correlation, change over time).
- Beats a pair of line charts when the claim is how the two variables moved together, loops, drifts, and reversals included, because two separate lines force the reader to reconstruct the pairing.
- Libraries: matplotlib `plot` with markers over the paired series. Office approximates it with a scatter with straight lines. recharts has no native form.
- Caution: the path's direction must be legible, with the start and end marked and dated. An unmarked loop is decoration.

### 2D histogram

- Data: two quantitative variables with too many observations for a scatter plot, binned into rectangles colored by count per bin.
- Answers: correlation as density (FT correlation, distribution).
- Beats a scatter plot when overplotting has saturated the scatter into a solid mass, because density is then the only honest reading left.
- Libraries: matplotlib `hist2d`. Office and recharts have no native form.
- Caution: bin size on both axes sets the apparent structure, as with the histogram. State it, and remember the form shows where points are dense, not the individual points a claim may rest on.

### Hexbin

- Data: the 2D histogram's data, binned into hexagons instead of rectangles.
- Answers: correlation as density (FT correlation, distribution).
- Beats the 2D histogram when the rectangular grid's edges impose a visible lattice on the pattern, because hexagonal bins have no preferred direction and read as continuous density.
- Libraries: matplotlib `hexbin`. Office and recharts have no native form.
- Caution: the same bin-size caution as the 2D histogram, with the addition that hexagons invite a false sense of precision. The counts are still bin counts.

### Contour plot

- Data: a third quantitative variable over a two-variable grid, read as lines or bands of equal value.
- Answers: correlation across a field (FT correlation, spatial).
- Beats a table when the claim is the shape of the surface, its peaks, ridges, and gradients, over the grid.
- Libraries: matplotlib `contour` and filled `contourf`, with the tricontour variant serving the same form over irregularly spaced observations. Office Surface is the 3D relative, entered under Fields, surfaces, and profiles. recharts has no native form.
- Caution: interpolation between grid points is a model, not data. Where observations are sparse, show them on the plot or the bands assert knowledge the grid does not have.

### Heatmap

- Data: one quantitative value for every cell of a two-way category or category-by-time grid.
- Answers: correlation across two categorical dimensions (FT correlation, change over time). This is the form the skill's task test names when a deck owes both lookup and pattern: the values stay printed in the cells while color carries the magnitude pattern.
- Beats a table when the pattern across the grid is the claim and the values still matter, and beats a set of bar charts whenever the grid is larger than a handful of rows.
- Libraries: matplotlib `imshow` and `pcolormesh`. Office approximates it with conditional formatting on a table. recharts builds it from custom cells inside a composed chart.
- Caution: the color scale is an editorial choice. A diverging scale asserts a meaningful midpoint, so use one only where a true center exists, and print the values, since color alone cannot be read precisely.

### Scatterplot matrix

- Data: several quantitative variables, every pair plotted in a grid of small scatter panels.
- Answers: correlation, all pairs at once (FT correlation).
- Beats a table of correlation coefficients when the relationships' shapes, not just their strengths, must be screened, because coefficients hide curves and outliers that the panels show.
- Libraries: matplotlib builds it from a grid of `scatter` axes (the pandas and seaborn extensions automate it). Office and recharts have no native form.
- Caution: it is a screening instrument for analytical audiences and appendix slides. On a main slide it asks the audience to read a dozen charts at once, against the one-exhibit rule's intent.

### Parallel coordinates

- Data: many observations, each with values on several quantitative variables, drawn as one line per observation across parallel axes.
- Answers: correlation and pattern across many variables (FT correlation, ranking).
- Beats a table when clusters and trade-off patterns across four or more variables are the claim, which no set of pairwise charts assembles.
- Libraries: no native form in any of the three, and matplotlib builds it from `plot` over rescaled axes (the pandas extension automates it). Office and recharts have no form.
- Caution: axis order changes every pattern the chart shows, and overplotting saturates fast. Filter or highlight the few lines the claim rests on, and treat it as an analytical and appendix form.

## Deviation and range

### Diverging bar chart

- Data: one signed quantitative value per category, measured from a meaningful zero or neutral point, such as agreement minus disagreement, or growth against decline.
- Answers: deviation (FT deviation, item).
- Beats a standard bar chart when the sign is the first fact, because bars growing from a center line make direction the primary read and magnitude the second.
- Libraries: Office Bar with negative values, matplotlib `barh` in both directions, recharts BarChart with stacked signed values. Variants: the tornado chart (paired bars for sensitivity ranges) and the population pyramid (age bands by sex), both this form with paired series.
- Caution: the center must be a real zero or neutral point. Diverging from an arbitrary center manufactures a deviation story.

### Dumbbell chart

- Data: exactly two values per category, before and after, target and actual, or two groups.
- Answers: deviation between paired values (FT deviation, change over time).
- Beats a grouped bar chart when the size and direction of each gap is the claim, because the connecting line makes the gap itself the mark.
- Libraries: matplotlib from `scatter` joined by `hlines`. Office approximates it with a scatter and line combination. recharts approximates it inside ComposedChart.
- Caution: it shows the endpoints only. If the path between them matters, the form is a slope chart or a line chart, not this.

### Waterfall chart

- Data: a starting value, a sequence of signed increments and decrements with any subtotals, and the resulting end value.
- Answers: deviation accumulated into a bridge (FT magnitude, change over time).
- Beats a table when the audience must see how the total was built or eroded step by step, such as a profit bridge or a budget walk, because the floating bars make each step's contribution and the running level visible together.
- Libraries: Office Waterfall, matplotlib from `bar` with computed offsets, recharts from a stacked BarChart with a transparent base series.
- Caution: every bar that is a subtotal or total must be marked as one, in form and label. An unmarked total reads as one more increment and the bridge collapses.

### Error bar chart

- Data: point estimates with an uncertainty interval on one or both axes, over categories or a series.
- Answers: deviation expressed as uncertainty (FT deviation, distribution).
- Beats a table of intervals when the overlap or separation of the intervals is the claim, such as whether two estimates can be told apart at all.
- Libraries: matplotlib `errorbar`, Office as error bars added to a column, line, or scatter chart, recharts with its ErrorBar component on composed charts.
- Caution: the interval must be named, standard error, confidence interval, or range, in the source line. An unnamed interval invites the reader to assume the strongest one.

### Range band chart

- Data: a central series with a high and low bound per point, such as a forecast with its interval, a percentile band, or daily highs and lows.
- Answers: deviation as a band around a path (FT deviation, change over time).
- Beats a table when the widening or narrowing of the band is itself information, such as uncertainty growing over a forecast horizon.
- Libraries: matplotlib `fill_between` around a `plot`, recharts AreaChart with a ranged area. Office approximates the form with a stock high-low-close chart, which fixes the band's meaning to traded prices.
- Caution: the band's definition (which percentiles, which confidence level) is part of the data and belongs in the source line.

### Fan chart

- Data: a historical series continuing into nested forecast intervals of widening probability.
- Answers: deviation as graded uncertainty over time (FT deviation, change over time).
- Beats a single range band when the gradations of likelihood are the claim, as in central-bank inflation forecasts, because one band flattens likely and unlikely outcomes into one region.
- Libraries: matplotlib from layered `fill_between`. Office and recharts have no native form.
- Caution: analytical audiences only. The nested bands need their probability levels labelled on the chart, or the form reads as decoration.

## Flow and process

### Sankey diagram

- Data: flows of a quantity between nodes in stages, each flow's width proportional to its value, with conservation at each node.
- Answers: flow (FT flow, part-to-whole across stages).
- Beats a table when the redistribution itself is the claim, where a quantity starts, splits, merges, and ends, because a table of flows cannot be traced.
- Libraries: recharts Sankey. Office has no native form, and the skill's PPTX workflow already routes Sankey to a rendered image because PowerPoint has no native form for it. matplotlib has a dedicated sankey module for simple single-system diagrams. The alluvial diagram is the variant where the same items are followed across categorical stages rather than conserved quantities.
- Caution: flows that do not conserve, or stages that mix populations, draw a physically impossible picture. Check the node balances before building.

### Funnel chart

- Data: values at successive stages of one process, in order, from one cohort.
- Answers: flow as stage conversion (FT flow, magnitude).
- Beats a table when the drop between stages is the claim, because the narrowing makes the loss point visible at a glance.
- Libraries: Office Funnel, recharts FunnelChart. matplotlib builds it from centered `barh`.
- Caution: the stages must be one cohort passing through in order. Plotting unrelated category values in funnel shape borrows a conversion story the data does not tell.

### Chord diagram

- Data: flows or relationships between every pair of a small set of entities, in both directions.
- Answers: flow between peers (FT flow, correlation).
- Beats a table when the claim is the pattern of mutual exchange, who trades with whom and how asymmetrically, across the whole set at once.
- Libraries: no native form in any of the three. The form is built with D3 or Plotly and enters a deck as a rendered image.
- Caution: past about six entities the arcs become unreadable, and arc width at the rim is the only quantitative read. For larger sets, a heatmap of the same matrix states the values honestly.

### Network graph

- Data: entities as nodes and relationships as edges, with no quantitative axis.
- Answers: flow and structure (FT flow). Under this skill it is a diagram, and the Diagrams section governs its layout.
- Beats a table when the structure itself, clusters, bridges, and isolates, is the claim, because an adjacency table cannot be seen as a structure.
- Libraries: no native chart form in any of the three. matplotlib draws it through the networkx extension. PowerPoint has no native form, and the skill's workflow renders it as an image.
- Caution: node position in a force layout is an artifact of the layout algorithm, not data. Never let a reader infer importance from a position the algorithm chose.

## Spatial

### Choropleth map

- Data: one quantitative value per geographic region.
- Answers: spatial (FT spatial).
- Beats a table when the geographic pattern, clustering, gradients across borders, is the claim. When the claim is the values themselves, a sorted bar chart of the regions beats the map, because region size on the map is land area, not importance.
- Libraries: Office Filled Map, matplotlib through the geopandas extension. recharts has no native form.
- Caution: values must be normalized, rates or per-capita, never raw counts, or the map mostly shows where people live. Large empty regions dominate the ink regardless of their weight in the story.

### Proportional symbol map

- Data: one quantitative value per geographic point or region, carried by symbol size at its location.
- Answers: spatial with magnitude (FT spatial, magnitude).
- Beats a choropleth when the values are counts that must not be normalized away, or when the geography is points (sites, stores, incidents) rather than regions.
- Libraries: matplotlib `scatter` over a map base through the geopandas or cartopy extensions. Office approximates it with a bubble map. recharts has no native form.
- Caution: symbol area, not radius, scales to value, as with the bubble chart. Overlapping symbols in dense areas need transparency or displacement, stated rather than hidden.

## Fields, surfaces, and profiles

### Quiver plot

- Data: a vector, direction and magnitude, at each point of a two-dimensional grid, such as wind or flow over a field.
- Answers: spatial pattern of a field (FT spatial).
- Beats a table whenever the field's structure, rotation, convergence, shear, is the claim, because the structure exists only in the spatial arrangement.
- Libraries: matplotlib `quiver`. The wind barb variant encodes speed in the barb feathers by meteorological convention. Office and recharts have no native form.
- Caution: arrow length scaling is a free parameter that can exaggerate or flatten the field. State the scale with a key arrow on the chart.

### Streamline plot

- Data: a vector field, drawn as curves that follow the field's direction everywhere.
- Answers: spatial pattern of a field (FT spatial).
- Beats a quiver plot when the claim is the flow's paths and topology rather than local values at grid points, because streamlines integrate the field into visible trajectories.
- Libraries: matplotlib `streamplot`. Office and recharts have no native form.
- Caution: streamline density is a drawing choice, not data density. A uniform seeding must not be allowed to read as more flow in one region than another.

### Surface chart

- Data: a third quantitative variable as height over a two-variable grid.
- Answers: spatial pattern of a field (FT spatial, correlation).
- Beats a contour plot only when the audience must grasp the terrain as an object and no value must be read off it precisely.
- Libraries: Office Surface (with its wireframe and contour-projection variants), matplotlib `plot_surface` and `plot_trisurf` for irregular grids. recharts has no native form.
- Caution: this is a 3D form, and the standing cautions on 3D apply in full: perspective hides the far side, and height from an angled view cannot be judged. The contour plot is the same data stated honestly on the plane, and the skill's chart defect rules treat 3D chart effects as defects on explanatory slides.

### Radar chart

- Data: several quantitative variables, on comparable scales, for one to about three items.
- Answers: multivariate profile (FT magnitude, correlation). Zelazny's classes do not reach it, and it answers no single comparison, it shows a profile's shape.
- Beats a table when the claim is the profile's overall shape, balanced versus spiked, and beats a grouped bar chart only while items stay at about three or fewer.
- Libraries: Office Radar (plain, marked, and filled variants), recharts RadarChart, matplotlib `plot` on polar axes.
- Caution: the polygon's area depends on the order of the axes, so the shape is partly an artifact. All axes must share one scale starting at zero, and the axis order must be fixed and stated, never tuned to flatter a profile.

### Polar chart

- Data: a quantitative value as a function of a cyclical variable, angle for the cycle and radius for the value.
- Answers: time series over a cycle (FT change over time, spatial direction).
- Beats a line chart only when the cycle's closure is the point, when the end must visibly meet the beginning, such as direction frequencies or a daily cycle read as a loop.
- Libraries: matplotlib polar axes. The coxcomb (Nightingale rose) is the variant carrying category totals as sector areas on the same axes. Office approximates the form with a radar chart, which uses straight spokes and polygon edges rather than a true polar grid. recharts has no true polar line form.
- Caution: radius judgements are weak and area grows with the square of the radius. For values that must be compared precisely, the line chart on a straight axis wins.

## Composition and contested forms

### Combo (composed) chart

- Data: two series families of different chart forms sharing one category or time axis, such as columns for volume with a line for rate.
- Answers: two comparisons read together (the classes of its parts).
- Beats two separate exhibits when the relationship between the two families at each point of the shared axis is the claim, because separating them forces the reader to align the axes mentally. Choose the parts from this catalogue first; compose only after both parts are chosen.
- Libraries: Office Combo, recharts ComposedChart, matplotlib by layering forms on shared axes.
- Caution: the composed forms must share a comparable scale story. If the two families need unrelated scales to be readable, the composition is two exhibits wearing one frame, and the slide splits.

### Dual-axis chart

- Data: two quantitative series in different units or scales over a shared category or time axis, each with its own value axis.
- Answers: correlation between series of unlike units, in exploratory use.
- Beats a table in analytical and exploratory work, where an analyst who knows both series tests whether they move together before committing to a claim.
- Libraries: Office as a combo chart with a secondary axis, recharts ComposedChart with a second Y axis, matplotlib `twinx`.
- Caution: Independent axis scaling can manufacture or erase an apparent correlation at will, so the form is barred from explanatory slides: the skill's standing layout rule gives a slide chart no secondary axis, and that rule is not amended by this entry. Where two unlike series must appear on an explanatory slide, the forms are small multiples or two exhibits, or the series are indexed to a shared base and drawn on one axis with the indexing stated.

### Small multiples

- Data: one chart form repeated across the slices of a category, every panel in identical format and scale.
- Answers: whichever comparison its panels carry, across slices (FT change over time, magnitude, distribution).
- Beats a multi-series chart when series count passes what one plot can hold legibly, and beats a table when the per-slice pattern must be compared, not just the per-slice values.
- Libraries: every library builds it by repetition, and matplotlib's subplot grids are the native mechanism.
- Caution: the identical scale is the form. The moment one panel rescales, the multiples become separate charts making separate claims. Panels over incommensurable categories manufacture a comparison and are barred.

### Gauge chart

- Data: one quantitative value against a scale with stated bands or a target.
- Answers: item against a standard (FT magnitude, deviation).
- Beats a bare hero number only when the value's position within a meaningful range is the claim, such as utilization against capacity bands.
- Libraries: no native form in Office. recharts approximates it with a RadialBarChart. matplotlib builds it from a polar bar segment.
- Caution: it spends a whole exhibit on one number that a bullet chart list or a hero number with its range stated in text usually carries better. The bands must be real thresholds, and a gauge whose bands are decorative is ornament, not evidence.

### 3D chart variants

- Data: any of the bar, column, pie, line, area, or surface shapes above, rendered with a depth axis that carries no variable.
- Answers: the same comparison as the flat form it decorates.
- Beats a table: never. Do not use on an explanatory slide; choose the flat form.
- Libraries: Office offers 3-D subtypes across most families; matplotlib offers them through mplot3d; recharts offers none.
- Caution: the standing caution applies in full. Depth that carries no variable distorts the variables that do: front slices and bars read larger, far values hide, and position on a common scale, the most accurate channel, is destroyed. The skill's exhibit rules treat 3D chart effects as a defect subset on explanatory slides, and reference graphics in a dense-profile appendix are the only place a studied 3D form, such as a true surface, is entertained. Choose the flat form.

## Not in this catalogue

Do not use these forms: the ridgeline plot (stacked density curves per group), the horizon chart, circle packing, Voronoi treemaps, and the bar chart race and other animated forms — a slide is a static exhibit. A form not listed anywhere in this catalogue is added as a new entry first, with the same fields as the entries here, never improvised at build time.
