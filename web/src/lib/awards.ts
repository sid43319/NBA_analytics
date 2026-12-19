// Compact labels for the season table and hero chips.
export function shortAward(label: string): string {
  return label
    .replace("NBA Champion", "Champion")
    .replace(" 1st Team", " 1st")
    .replace(" 2nd Team", " 2nd")
    .replace(" 3rd Team", " 3rd")
    .replace("Defensive Player of the Year", "DPOY")
    .replace("Rookie of the Year", "ROY")
    .replace("Sixth Man of the Year", "6MOY")
    .replace("Most Improved Player", "MIP")
    .replace("All-Star Game MVP", "ASG MVP")
    .replace("NBA Cup All-Tournament", "Cup All-Tourney");
}
