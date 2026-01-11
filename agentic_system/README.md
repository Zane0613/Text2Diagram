## Terminal 1

cd /home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev/agentic_system/render_workflow/utils
npm run dev

## Terminal 2

conda activate image-template-agent
cd /home/ubuntu/tfwang/code/docvis/zytao/text2diagram_dev
python -m agentic_system.workflow

#### Multiple Model Comparison(Default)
python -m agentic_system.workflow

#### Modify Test Text
python -m agentic_system.workflow --text "test text"

#### Single Model Temporal Save
python -m agentic_system.workflow --temporal
python -m agentic_system.workflow --temporal --text "test text"
