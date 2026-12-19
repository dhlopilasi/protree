"""Rebuild legacy-format run JSONs from the Drive summary CSVs + one full JSON per batch (fields constant per batch)."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from protree.data.named_stream import NamedStreamGeneratorFactory

S = Path(sys.argv[1])
BATCHES = {
    "chunk1000_grace40": dict(csv_id="1XOlsoEAxXiYZmHui-bGbOu20-z5QRDTE", sample=("dynamic_1000__mixed1.json", "19nTbwQRQUz1bZSCo1DPUjxHbi-UwccEk"),
                              arm="dynamic_1000", n_blocks=100, grace="40"),
    "chunk3000_grace20": dict(csv_id="1YL8RJ7F02itjA4Eo4ZtKExteJevu4Jcr", sample=("dynamic_3000__mixed1.json", "1hsqzZl2y3j92TkuJHcZldshrga_PQRgE"),
                              arm="dynamic_3000", n_blocks=34, grace="20"),
}
num = lambda v: None if v == "" else float(v)
ints = lambda v: [int(x) for x in v.split()] if v else []
for batch, b in BATCHES.items():
    out = S / batch / "runs"; out.mkdir(parents=True, exist_ok=True)
    for r in csv.DictReader(open(S / f"{batch}.csv", encoding="utf-8")):
        stream = r["Data stream"]
        ds = NamedStreamGeneratorFactory.create(name=stream)
        assert ints(r["drift_positions"]) == list(ds.drift_position), stream
        d = {"stream": stream, "explainer": "APete", "explainer_kwargs": {"alpha": "0.05"},
             "block_size": int(r["Chunk size"]), "n_trees": 100, "racep_grace_period": int(r["racep_grace_period"]),
             "measure": "prototype_reassignment_impact", "strategy": "total",
             "distance_effective": "l2 (original script does not forward --distance)", "random_seed": 42,
             "n_samples": 100000, "drift_positions": ints(r["drift_positions"]), "drift_duration": ds.drift_duration,
             "alarms": ints(r["alarms"]), "TP": int(r["TP"]), "FN": int(r["FN"]), "FP": int(r["FP"]),
             "precision": num(r["precision"]), "recall": num(r["recall"]),
             "mean_detection_delay_samples": num(r["mean_detection_delay_samples"]), "n_blocks": b["n_blocks"],
             "time_total_s": float(r["time_total_s"]), "time_learn_s": float(r["time_learn_s"]),
             "time_detect_s": float(r["time_detect_s"]), "time_detect_per_block_s": float(r["time_detect_per_block_s"]),
             "block_timings_omitted": True, "arm": b["arm"],
             "provenance": {"commit": r["commit"], "uncommitted_changes_in_protree": r["uncommitted_changes_in_protree"] == "True",
                            "python": "3.13.18",
                            "command": ["experiments/run_all.py", "--out", f"/content/drive/MyDrive/racep_replication/{batch}",
                                        "--arms", b["arm"], "--grace_period", b["grace"], "--max_minutes", "200"]},
             "legacy_reconstruction": {"summary_csv_drive_id": b["csv_id"], "batch_constant_fields_from": b["sample"][0],
                                       "batch_constant_fields_drive_id": b["sample"][1],
                                       "original_json": f"MyDrive/racep_replication/{batch}/runs/{b['arm']}__{stream}.json",
                                       "note": "times rounded to 0.01 s as in the summary CSV; per-block timings not copied"}}
        (out / f"{b['arm']}__{stream}.json").write_text(json.dumps(d, indent=2), encoding="utf-8")
    print(batch, len(list(out.glob('*.json'))))
