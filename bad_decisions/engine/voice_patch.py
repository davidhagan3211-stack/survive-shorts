"""Adds the hidden phoneme durations of the free Kokoro voice model to its outputs: model.onnx -> timed.onnx"""
import onnx
m=onnx.load("model.onnx"); g=m.graph
c=[(i,n) for i,n in enumerate(g.node) if n.op_type in("Round","Clip","ReduceSum","Sigmoid")]
for i,n in c[:14]: print(i,n.op_type,n.name,n.output[0])
r=next(n for n in g.node if n.op_type=="Round"); clip=[n for n in g.node if r.output[0] in n.input]; print("after round:",[(n.op_type,n.name) for n in clip])
o=(clip[0] if clip and clip[0].op_type in("Clip","Max") else r).output[0]
g.node.append(onnx.helper.make_node("Cast",[o],["duration"],to=onnx.TensorProto.INT64)); g.output.append(onnx.helper.make_tensor_value_info("duration",onnx.TensorProto.INT64,None)); onnx.save(m,"timed.onnx")
